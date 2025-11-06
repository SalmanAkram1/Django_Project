import time
from django.core.cache import cache

class SimpleCircuitBreaker:
    def __init__(self, name, failure_threshold=3, timeout=120, window=60):
        self.name = name
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.window = window

    def call(self, func, *args, **kwargs):
        state = cache.get(f"circuit:{self.name}", "closed")
        if state == "open":
            raise Exception(f"Circuit open for {self.name}")

        try:
            result = func(*args, **kwargs)
            # Reset on success
            cache.delete(f"failures:{self.name}")
            return result
        except Exception as e:
            self._record_failure()
            if self._should_open():
                cache.set(f"circuit:{self.name}", "open", timeout=self.timeout)
            raise e

    def _record_failure(self):
        key = f"failures:{self.name}"
        now = time.time()
        failures = cache.get(key, [])
        failures = [t for t in failures if now - t < self.window]
        failures.append(now)
        cache.set(key, failures, timeout=self.window + 10)

    def _should_open(self):
        failures = cache.get(f"failures:{self.name}", [])
        return len(failures) >= self.failure_threshold