# HRMS Performance Optimization Documentation

This document describes the design, implementation, and verification of performance optimizations applied to the HRMS portal.

---

## 1. System Architecture

The optimization is divided into multiple tiers:

```
                  ┌──────────────────────────────┐
                  │       Browser Request        │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │ Performance logging (M-ware) │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │    Django Caching (Page)     │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │         Service Layer        │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │     Low-Level Caching        │
                  └──────────────┬───────────────┘
                                 │
                                 ▼
                  ┌──────────────────────────────┐
                  │      Optimized ORM/SQL       │
                  └──────────────────────────────┘
```

---

## 2. Implemented Optimization Modules

### Module 2: Django Sessions
- **Expiration Configuration**: Configured session security settings in `settings.py` for standard corporate session age policies:
  - `SESSION_COOKIE_AGE = 1800` (auto-expire after 30 minutes of inactivity).
  - `SESSION_SAVE_EVERY_REQUEST = True` (extends session expiry on every user click).
- **Metadata Cache**: Stored critical values (role, email, department, theme preferences) in the session upon sign-in.
- **Session Fixation Prevention**: Invokes `request.session.cycle_key()` on login to prevent fixation vulnerabilities.

### Modules 3 & 4: Caching Layer (Page & Low-Level)
- Configured local memory cache (`LocMemCache`) inside Django settings.
- **Page Caching**:
  - Dashboard: Cached for 2 minutes (`@cache_page(120)`) and partitioned per user via `@vary_on_cookie`.
  - Employee List: Cached for 10 minutes (`@cache_page(600)`).
  - Department List: Cached for 30 minutes (`@cache_page(1800)`), invalidated automatically when departments are added, edited, or deleted using `cache.clear()`.
- **Low-Level Cache keys**:
  - `employee_stats`: Cached for 2 minutes.
  - `department_stats`: Cached for 30 minutes.
  - `payroll_summary`: Cached for 10 minutes.

### Module 5: Query Optimization (N+1 Prevention)
- Prevented N+1 query loops:
  - Employed `.select_related('department')` and `.prefetch_related('skills')` on Employee listings.
  - Employed `.select_related('department', 'profile')` on detailed Employee profiles.
  - Employed `.select_related('employee', 'employee__department')` on Attendance logs.

### Module 6: Pagination rules
- Enforced strict database paging constraints:
  - Employee listing: 20 entries per page.
  - Department listing: 10 entries per page.
  - Attendance log: 50 entries per page.
- Created navigation bars supporting `First`, `Previous`, `Next`, and `Last` buttons.

### Module 9: Performance Logging Middleware
- Built a custom middleware `PerformanceLoggingMiddleware` under `middleware/performance.py`.
- Computes execution speed and queries count for every HTTP response. If processing exceeds 500 ms, logs a warning entry to `logs/performance.log`.

### Module 10: Database Indexing
- Built a database B-Tree index on the `status` field of the `Employee` model:
  ```python
  models.Index(fields=['status'], name='idx_employee_status')
  ```
- Accelerates filtered searches and counts on large datasets.

---

## 3. Profiling & Scaling Results

On a database scale of **5,000 Employees, 10 Departments, and 50,000 Attendance logs**:

| Page/Endpoint | URL | Cold Cache Time (ms) | Cold Queries | Warm Cache Time (ms) | Warm Queries |
| --- | --- | --- | --- | --- | --- |
| **Dashboard Load** | `/accounts/dashboard/` | 377.45 ms | 11 | 7.11 ms | 6 |
| **Employee List** | `/employees/` | 32.60 ms | 10 | 4.70 ms | 6 |
| **Employee Search** | `/employees/?search=John` | 33.15 ms | 10 | 4.11 ms | 6 |
| **Department List** | `/departments/` | 14.34 ms | 8 | 4.90 ms | 6 |
| **API Dept Report** | `/api/v1/reports/department-summary/` | 7.74 ms | 5 | 4.05 ms | 5 |
| **API Attendance Report** | `/api/v1/reports/attendance-summary/` | 3.42 ms | 5 | 4.49 ms | 5 |
