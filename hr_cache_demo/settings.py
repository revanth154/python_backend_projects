"""
Django settings for hr_cache_demo project.

This project demonstrates a caching strategy for a Django HR/Employee
Management API, built on top of PostgreSQL + Redis.

Key idea:
    - PostgreSQL remains the single source of truth.
    - Redis (via django-redis) is used as a read-through / write-invalidate
      cache in front of expensive or frequently-requested read APIs.
    - The cache layer NEVER stores sensitive data (salary, bank details,
      passwords, personal documents, permission data) — see
      core/cache_utils.py -> SENSITIVE_CACHE_KEYWORDS and CacheGuard.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-secret-key-change-me")

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "employees",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "hr_cache_demo.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "hr_cache_demo.wsgi.application"

# ---------------------------------------------------------------------------
# Database — PostgreSQL is the system of record. All cache misses / cache
# failures fall back to this database transparently.
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "hr_cache_demo"),
        "USER": os.environ.get("POSTGRES_USER", "postgres"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

# For local demo/benchmarking without a real Postgres server, SQLite can be
# swapped in by setting USE_SQLITE_FOR_DEMO=True.
if os.environ.get("USE_SQLITE_FOR_DEMO", "True") == "True":
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# CACHING
# ---------------------------------------------------------------------------
# Two cache aliases are configured:
#   "default" -> general purpose cache (Redis backend, django-redis)
#   "stats"   -> a separate, shorter-TTL cache specifically for volatile
#                aggregate/statistics data, kept isolated so it can be
#                flushed independently without touching rarely-changing
#                reference data (departments/designations/leave policy).
#
# If REDIS_URL is not reachable, django-redis is configured with
# IGNORE_EXCEPTIONS=True so the app degrades gracefully to hitting
# PostgreSQL directly instead of raising 500 errors (see Task 5).
REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/1")
REDIS_STATS_URL = os.environ.get("REDIS_STATS_URL", "redis://127.0.0.1:6379/2")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,  # Task 5: never let a Redis outage break the API
            "SOCKET_CONNECT_TIMEOUT": 2,
            "SOCKET_TIMEOUT": 2,
        },
        "KEY_PREFIX": "hrcache",
        "TIMEOUT": 60 * 30,  # default 30 min fallback timeout
    },
    "stats": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_STATS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "IGNORE_EXCEPTIONS": True,
            "SOCKET_CONNECT_TIMEOUT": 2,
            "SOCKET_TIMEOUT": 2,
        },
        "KEY_PREFIX": "hrstats",
        "TIMEOUT": 60 * 2,  # default 2 min fallback timeout
    },
}

# When Redis is completely unavailable in a local/dev/demo environment
# (e.g. this sandbox), fall back to Django's LocMemCache so the project
# still runs end-to-end. Toggle with USE_LOCMEM_CACHE=True.
if os.environ.get("USE_LOCMEM_CACHE", "False") == "True":
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "hr-default-cache",
            "TIMEOUT": 60 * 30,
        },
        "stats": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "hr-stats-cache",
            "TIMEOUT": 60 * 2,
        },
    }

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

# Logging: surface cache errors/fallbacks instead of hiding them silently.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "core.cache_utils": {"handlers": ["console"], "level": "INFO"},
        "employees": {"handlers": ["console"], "level": "INFO"},
    },
}
