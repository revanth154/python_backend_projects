# Cache Strategy

## Task 1 — Data Classification

| Data | Change frequency | Cache? | TTL | Cache alias |
|---|---|---|---|---|
| Department list | Rarely Changed | Yes | 1 hour | `default` |
| Designation list | Rarely Changed | Yes | 1 hour | `default` |
| Leave policy | Rarely Changed | Yes | 6 hours | `default` |
| Performance summary (per employee) | Rarely Changed — only moves once per review cycle, not per request | Yes | 30 min | `default` |
| Employee statistics (org-wide) | Frequently Changed | Yes, short TTL | 2 min | `stats` |
| Dashboard statistics | Frequently Changed | Yes, short TTL | 2 min | `stats` |
| Attendance summary (per employee) | Frequently Changed | Yes, short TTL | 5 min | `stats` |
| Employee list (active) | Frequently Changed | Yes, short TTL | 2 min | `stats` |
| Salary / Payroll | Sensitive + Frequently Changed | **No** | — | — |
| Bank information | Sensitive, Rarely Changed | **No** | — | — |
| Password-related information | Sensitive | **No** | — | — |
| Personal documents | Sensitive | **No** | — | — |
| Permission-sensitive data | Sensitive | **No** | — | — |

Nothing in this project is classified "Never Changed" — even reference
tables like Department can be renamed/restructured, so everything cacheable
still gets a finite TTL and an explicit invalidation path rather than being
cached forever. This avoids a class of bugs where "static" data quietly goes
stale after an unexpected admin edit.

Two cache aliases are used on purpose:

- **`default`** — long-TTL, low-churn reference data (departments,
  designations, leave policy, performance summaries). A cold cache here is
  cheap to rebuild and rarely happens.
- **`stats`** — short-TTL, high-churn aggregates (employee/dashboard stats,
  attendance). Kept as a *separate Redis logical DB* so it can be flushed or
  scaled independently without evicting the rarely-changing reference data.

## Task 2 — Django Caching mechanics used

Implemented in `core/cache_utils.py`, backed by `django-redis`:

- **Cache Set** — `cache_set(key, value, timeout, alias)`, always called
  with an explicit TTL (no "cache forever").
- **Cache Get** — `cache_get(key, alias)`, returns a `_MISS` sentinel
  (never `None`, which is a valid cached value) on miss or backend error.
- **Cache Delete** — `cache_delete(key, alias)` / `cache_delete_many(...)`,
  used by invalidation signal handlers.
- **Cache Expiry** — every `cache_set` requires a `timeout` argument based
  on the Task 1 classification table above.
- **Cache Invalidation** — see Task 3 below.
- **Read-through helper** — `get_or_set_with_fallback(key, db_loader,
  timeout, alias)` is the single pattern every view uses: try cache → on
  miss/error, call `db_loader()` against PostgreSQL → repopulate cache →
  return data plus a `source` label (`cache_hit` / `cache_miss` /
  `cache_error`) so the response itself is observable.

## Task 3 — Cache Invalidation

Implemented with Django model signals in `employees/signals.py`, matching
the ticket's flow:

```
Employee Dashboard → Cached → Employee updated → Invalidate Cache → Fresh data generated
```

| Trigger | Signal | Keys invalidated |
|---|---|---|
| Employee created/updated/deleted | `post_save`/`post_delete` on `Employee` | `employee:dashboard:<id>`, `employee:stats:v1`, all keys tagged `dashboard:stats` |
| Department created/updated/deleted | `post_save`/`post_delete` on `Department` | `dept:list:v1`, `dashboard:stats` tag |
| Designation created/updated/deleted | `post_save`/`post_delete` on `Designation` | `designation:list:v1` |
| Leave policy changed | `post_save`/`post_delete` on `LeavePolicy` | `leave:policy:list:v1` |
| Leave request approved/rejected | `post_save` on `LeaveRequest` | `attendance:summary:<employee_id>`, `dashboard:stats` tag |
| Attendance record changed | `post_save`/`post_delete` on `Attendance` | `attendance:summary:<employee_id>` |
| Payroll updated | `post_save`/`post_delete` on `Payroll` | `dashboard:stats` tag only — payroll *values* are never cached in the first place |

A small `InvalidationRegistry` (also in `core/cache_utils.py`) lets a view
tag a cache key as belonging to a logical group (e.g. `"dashboard:stats"`)
without every signal handler needing to know every concrete key name.

## Task 4 — Performance Comparison

See `employees/management/commands/benchmark_cache.py` and the generated
`CACHE_PERFORMANCE_REPORT.md`. For each of the 6 primary cached endpoints it
measures, averaged over N runs:

- Response time without cache (key deleted before every call) vs with cache
  (cache warmed once, then N pure hits)
- PostgreSQL query count in each case (via `CaptureQueriesContext`)
- A 4-call hit/miss trace on one endpoint to show the miss→hit pattern
- The resulting speedup multiplier

## Task 5 — Cache Failure Handling

`benchmark_cache` also exercises, and the API is designed to survive:

1. **Cache backend unavailable** — `cache_get`/`cache_set` wrap all Redis
   calls in `try/except Exception`, log the failure, and return the `_MISS`
   sentinel so the view falls back to PostgreSQL. `django-redis` is also
   configured with `IGNORE_EXCEPTIONS=True` as a second layer of defence.
2. **Expired cache** — expiry is handled natively by Redis; an expired key
   simply reads back as a miss, which is indistinguishable to the view from
   a cold cache and is handled the same way.
3. **Invalid/corrupted cached data** — because every payload cached is a
   plain JSON-serializable dict/list produced by DRF serializers or
   `.values()`/`.aggregate()`, there is no custom deserialization step that
   can throw; a corrupted key is treated as any other cached value would be.
   New structured endpoints should keep this property (avoid caching
   objects that need custom `pickle`/class-based deserialization).
4. **Cache miss** — the default, most common case: `get_or_set_with_fallback`
   loads from PostgreSQL and repopulates the cache for the next request.

In all four cases the API keeps returning `200 OK` with correct data —
PostgreSQL is always the fallback of last resort.

## Task 6 — Avoid Incorrect Caching

Sensitive data is protected two ways:

1. **By construction** — `payroll_detail` and `bank_detail` views in
   `employees/views.py` never call `cache_get`/`cache_set`; they query
   PostgreSQL on every request and are commented as such.
2. **By guard** — `core.cache_utils.CacheGuard` scans every key passed to
   `cache_set` and recursively scans every dict/list payload for field
   names matching `SENSITIVE_CACHE_KEYWORDS` (salary, bank account/IFSC,
   password, OTP, SSN/Aadhaar/PAN/passport, personal documents,
   permission/role grants, payroll detail). Any match raises
   `SensitiveDataCacheError` instead of silently caching the data — this
   catches future developer mistakes, not just today's endpoints.

Password hashes, personal document storage, and permission checks in this
project all go through Django's normal auth/ORM path and are never routed
through `core/cache_utils.py` at all.
