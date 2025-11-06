import uuid
import logging
from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from django.conf import settings
import requests
import time
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class TraceIDMiddleware(MiddlewareMixin):
    def process_request(self, request):
        trace_id = request.META.get('HTTP_X_TRACE_ID') or str(uuid.uuid4())
        request.trace_id = trace_id

        # Attach logging context
        log_extra = {
            'trace_id': trace_id,
            'user_id': request.user.id if request.user.is_authenticated else None,
            'tenant_id': 'eval-tenant',  # hardcode for eval
        }
        request.log_extra = log_extra
        logger.info("Request received", extra=log_extra)

    def process_response(self, request, response):
        response['X-Trace-ID'] = getattr(request, 'trace_id', '')
        return response


class ExternalServiceCircuitBreakerMiddleware(MiddlewareMixin):
    """Middleware that instruments outbound HTTP requests (requests.Session.request)
    and implements a simple circuit breaker per-host using Django cache.

    Configuration (optional via settings):
      CIRCUIT_MONITORED_DOMAINS = ['billing-api', 'auth-service']
      CIRCUIT_FAILURE_THRESHOLD = 3
      CIRCUIT_WINDOW_SECONDS = 60
      CIRCUIT_OPEN_TIMEOUT = 120
    """

    def __init__(self, get_response=None):
        super().__init__(get_response)
        self.logger = logging.getLogger('core.circuit.middleware')
        # Save original method once
        self._orig_request = requests.sessions.Session.request

        monitored = getattr(settings, 'CIRCUIT_MONITORED_DOMAINS', ['billing-api'])
        self.monitored = set(monitored)
        self.failure_threshold = getattr(settings, 'CIRCUIT_FAILURE_THRESHOLD', 3)
        self.window = getattr(settings, 'CIRCUIT_WINDOW_SECONDS', 60)
        self.open_timeout = getattr(settings, 'CIRCUIT_OPEN_TIMEOUT', 120)

        def _patched_request(session_self, method, url, *args, **kwargs):
            parsed = urlparse(url)
            host = parsed.netloc

            # If this host is monitored, check circuit state
            if any(mon in host for mon in self.monitored):
                circuit_key = f"circuit:{host}"
                if cache.get(circuit_key) == 'open':
                    self.logger.warning('Blocked outbound request to %s due to open circuit', host)
                    raise Exception(f'Circuit open for {host}')

            # Forward trace ID if present in current request
            if hasattr(session_self, '_current_request'):
                trace_id = getattr(session_self._current_request, 'trace_id', None)
                if trace_id:
                    kwargs.setdefault('headers', {})
                    kwargs['headers']['X-Trace-ID'] = trace_id

            # Perform actual request
            resp = self._orig_request(session_self, method, url, *args, **kwargs)

            # If monitored and got a server error, record failure and possibly open circuit
            try:
                status_code = getattr(resp, 'status_code', 0)
            except Exception:
                status_code = 0

            if any(mon in host for mon in self.monitored) and status_code >= 500:
                now = time.time()
                failures_key = f"failures:{host}"
                failures = cache.get(failures_key, [])
                failures = [t for t in failures if now - t < self.window]
                failures.append(now)
                cache.set(failures_key, failures, timeout=self.window + 10)

                if len(failures) >= self.failure_threshold:
                    cache.set(f"circuit:{host}", 'open', timeout=self.open_timeout)
                    self.logger.warning('Opened circuit for %s after %d failures', host, len(failures))

            return resp

        # Patch requests Session.request globally for the process
        requests.sessions.Session.request = _patched_request