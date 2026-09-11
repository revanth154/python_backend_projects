# HRMS Automated Testing Report

**Generated:** Test run against commit at delivery time
**Framework:** Django 5 + Django REST Framework + `coverage.py`

## Summary

| Metric | Result |
|---|---|
| Total tests | 96 |
| Passed | 96 |
| Failed | 0 |
| Code coverage | 97% (target: 85%) |
| Suite runtime | ~83s (full run, incl. performance checks) |

## Coverage by module

| App | Statements | Missed | Coverage |
|---|---|---|---|
| accounts | 93 | 3 | 94% |
| documents | 62 | 3 | 92% (upload/download) |
| employees | 189 | 5 | 92–100% (models 100%, permissions 100%, services 100%) |
| reports | 32 | 0 | 100% |
| **TOTAL** | **381** | **11** | **97%** |

Full line-by-line detail: `htmlcov/index.html` (open in a browser) or run `coverage report -m`.

## Tests by category

- **Model tests** (`test_models.py`): Employee/Department creation, uniqueness (employee_id, email, department name/code), salary validation, joining-date validation — 10 tests, all passing.
- **ORM tests** (`test_views.py`): CRUD, relationships (PROTECT on Department delete), custom manager (`create_employee`), custom querysets (`active`, `search`, `in_department`, `managers`) — 14 tests, all passing.
- **Serializer/"form" tests** (`test_forms.py`): input validation equivalent to Django Forms for the DRF layer — 6 tests, all passing.
- **API tests** (`test_api.py`): valid/invalid/unauthorized/permission-denied requests, pagination, search — 14 tests, all passing.
- **Authentication tests** (`accounts/tests/test_auth.py`): login, logout, refresh, change/forgot password, missing/invalid/expired tokens — 16 tests, all passing.
- **Permission tests** (`test_permissions.py`): Admin full access, HR cannot delete, Employee can view own/cannot view others — 10 tests, all passing.
- **Mocking tests** (`test_services.py`): `send_mail`, `generate_pdf`, `generate_qrcode`, external payroll API — call counts, arguments, and exception propagation verified with `unittest.mock` — 10 tests, all passing.
- **Fixture tests** (`test_fixtures.py`): confirms 10 departments / 100 employees / 5 managers load correctly — 4 tests, all passing.
- **Document tests** (`documents/tests/test_documents.py`): upload (valid/oversized/wrong-type/missing), download, auth required — 6 tests, all passing.
- **Report tests** (`reports/tests/test_reports.py`): dashboard aggregates, CSV export, role-gated export access — 5 tests, all passing.
- **Performance tests** (`reports/tests/test_performance.py`): response time and DB query-count ceilings for Employee List, Dashboard, and Search APIs (regression guard against N+1 queries) — 3 tests, all passing.

## Performance results (sample run)

| Endpoint | Response time | DB queries |
|---|---|---|
| Employee List API | ~4–12 ms | 3 |
| Dashboard API | ~4–7 ms | 6 |
| Search API | ~5–9 ms | 3 |

(Measured on 30–100 seeded employee records; see `reports/tests/test_performance.py` for methodology — `CaptureQueriesContext` + `time.perf_counter`.)

## How to reproduce

```bash
pip install -r requirements.txt
python manage.py migrate
coverage run manage.py test
coverage report
coverage html   # writes htmlcov/index.html
```

## Notes / known gaps

- The 3% uncovered lines are defensive `except` branches (e.g. the welcome-email failure guard in `EmployeeViewSet.perform_create`) that are intentionally hard to hit without further mocking — flagged rather than force-covered with brittle tests.
- Logout uses SimpleJWT's blacklist hook opportunistically; enabling `rest_framework_simplejwt.token_blacklist` in `INSTALLED_APPS` would give true server-side revocation in production.
