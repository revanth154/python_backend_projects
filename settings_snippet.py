"""
Copy the relevant bits of this into the HRMS project's settings.py.
Not meant to be imported directly.
"""

INSTALLED_APPS = [
    # ... existing apps ...
    "rest_framework",
    "core",  # <-- add this reliability/error-handling app
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.middleware.CorrelationIdMiddleware",  # <-- add near the top
    # ... existing middleware ...
]

REST_FRAMEWORK = {
    # ... existing DRF config ...
    "EXCEPTION_HANDLER": "core.exception_handler.hrms_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.AnonRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "user": "1000/day",
        "anon": "100/day",
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s [%(levelname)s] %(name)s "
                       "[correlation_id=%(correlation_id)s] %(message)s",
            "defaults": {"correlation_id": "-"},
        },
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
    },
    "loggers": {
        "hrms.api": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.db.backends": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}

# Global request body size cap, backing the PAYLOAD_TOO_LARGE error code.
# Enforce in your reverse proxy (nginx `client_max_body_size`) as well —
# Django settings alone won't stop a huge request from reaching a worker.
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024   # 5 MB for form/JSON bodies
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10 MB for file uploads
