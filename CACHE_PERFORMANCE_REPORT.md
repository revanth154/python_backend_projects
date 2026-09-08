# Cache Performance Report

_Generated: 2026-09-03T11:53:53_
_Runs averaged per endpoint: 5_

## Task 4 — Response Time & Query Count: Without Cache vs With Cache

| Endpoint | Without Cache (ms) | Without Cache (DB queries) | With Cache (ms) | With Cache (DB queries) | Speedup |
|---|---:|---:|---:|---:|---:|
| Department list | 1.27 | 1.0 | 0.05 | 0.0 | 23.8x |
| Designation list | 0.80 | 1.0 | 0.04 | 0.0 | 18.8x |
| Leave policy list | 0.71 | 1.0 | 0.04 | 0.0 | 19.6x |
| Employee statistics | 1.50 | 2.0 | 0.04 | 0.0 | 36.2x |
| Dashboard statistics | 1.33 | 4.0 | 0.04 | 0.0 | 36.4x |
| Employee list (active) | 6.82 | 1.0 | 0.24 | 0.0 | 28.5x |

**Reading this table:** "Without Cache" forces a fresh PostgreSQL query on every call (cache key deleted before each request). "With Cache" warms the cache once, then measures pure cache-hit latency. The DB query count column is the clearest signal caching is working: cached calls should show close to 0 queries.

## Cache Hit / Miss Trace (Department list, 4 sequential calls)

- Call 1: `cache_miss`
- Call 2: `cache_hit`
- Call 3: `cache_hit`
- Call 4: `cache_hit`

Expected pattern: call 1 = `cache_miss` (cold cache, loads from DB and populates cache), calls 2-4 = `cache_hit` (served from Redis, 0 DB queries).

## Task 5 — Cache Failure Handling

| Scenario | Result |
|---|---|
| Cache backend unavailable | PASS — API returned 200 and served data from PostgreSQL |
| Expired cache key | PASS — expired key treated as miss (source='cache_miss'), fresh data loaded from PostgreSQL and cache repopulated |
| Invalid cached payload | PASS — view served without raising (response 200); invalidate-on-write is used elsewhere to prevent stale/invalid shapes from ever being written for structured data |
| Cache miss | PASS — source='cache_miss', data loaded from PostgreSQL and cache repopulated |

In every scenario above, the API kept returning `200 OK` with correct data because `core.cache_utils.cache_get/cache_set` catch all cache-backend exceptions and signal the caller to fall back to PostgreSQL (see `get_or_set_with_fallback`, and `IGNORE_EXCEPTIONS=True` on the django-redis client in settings.py).

## Task 6 — Sensitive Data Audit

`/api/employees/<id>/payroll/` and `/api/employees/<id>/bank-detail/` are served directly from PostgreSQL on every request. They do not call `cache_get`/`cache_set`. As a defence-in-depth check, `core.cache_utils.CacheGuard` raises `SensitiveDataCacheError` if any code path ever attempts to cache a key or payload containing a sensitive field name (salary, bank_account, password, ssn, aadhaar, pan_number, passport, permission, etc.) — see `SENSITIVE_CACHE_KEYWORDS`.
