# Centralized Logging Setup

This project includes a centralized logging setup using Grafana, Loki, and Promtail. The logging infrastructure captures structured JSON logs from Django applications with trace IDs for request correlation.

## Quick Start

1. Start the logging stack:
```bash
docker-compose up -d
```

2. Access Grafana at http://localhost:3000 (anonymous access enabled for demo)

3. Configure Django to write logs to file:
```python
# Add to settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'json_file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/django.log',
            'formatter': 'json',
        },
    },
    'formatters': {
        'json': {
            '()': 'pythonjsonlogger.jsonlogger.JsonFormatter',
            'format': '%(asctime)s %(name)s %(levelname)s %(message)s trace_id=%(trace_id)s user_id=%(user_id)s tenant_id=%(tenant_id)s'
        }
    },
    'root': {
        'handlers': ['json_file'],
        'level': 'INFO',
    }
}
```

4. Example Loki Queries in Grafana:
- Find all logs: `{job="django_logs"}`
- Filter by trace ID: `{job="django_logs"} | json | trace_id="abc123"`
- Filter by tenant: `{job="django_logs"} | json | tenant_id="tenant1"`
- Show error logs: `{job="django_logs"} | json | level="ERROR"`

## Components

- **Grafana**: Visualization and querying interface (port 3000)
- **Loki**: Log aggregation system (port 3100)
- **Promtail**: Log shipping agent that reads logs and sends to Loki

## Features

- Structured JSON logging with python-json-logger
- Trace ID propagation across services via X-Trace-ID header
- Log correlation by trace ID, user ID, and tenant ID
- Automatic timestamp parsing and indexing
- Demo environment with anonymous access enabled

## Directory Structure

```
.
├── docker-compose.yml      # Docker Compose configuration
├── loki-config.yaml       # Loki server configuration
├── promtail-config.yaml   # Promtail log shipping configuration
├── grafana/
│   └── provisioning/     # Grafana datasource configuration
│       └── datasources/
│           └── loki.yaml
└── logs/                 # Log files directory (created by Django)
```