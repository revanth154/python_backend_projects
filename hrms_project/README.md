# HRMS Automated Testing Suite

A complete, runnable Django + DRF project implementing the HRMS features
(Auth, Employee CRUD, Departments, File Upload, Reports, JWT) **together
with** the full automated test suite requested across Modules 1–12.

## Project layout

```
hrms_project/
├── hrms/                  # Django project (settings, urls)
├── accounts/               # Custom User model (Admin/HR/Employee roles) + auth APIs
│   └── tests/test_auth.py         # Module 5: login/logout/refresh/change-password/tokens
├── employees/
│   ├── models.py                  # Employee, Department, custom Manager/QuerySet
│   ├── serializers.py / views.py / permissions.py / services.py
│   ├── fixtures/                  # Module 8: departments.json / employees.json / users.json
│   └── tests/
│       ├── test_models.py         # Module 2 Practical Task 1
│       ├── test_views.py          # Module 3 Practical Task 2 (ORM/relationships/managers)
│       ├── test_forms.py          # DRF serializer validation
│       ├── test_api.py            # Module 4 Practical Task 3
│       ├── test_permissions.py    # Module 6 Practical Task 4
│       ├── test_services.py       # Module 7 Practical Task 5 (mocking)
│       ├── test_fixtures.py       # Module 8 Practical Task 6
│       └── factories.py           # shared test-data helpers
├── documents/               # Upload/Download
│   └── tests/test_documents.py
├── reports/                 # Dashboard + CSV export
│   └── tests/
│       ├── test_reports.py
│       └── test_performance.py    # Module 11
├── logs/                    # application.log / error.log / test.log (Module 9)
├── .coveragerc               # Module 10: 85% minimum coverage gate
├── TESTING_REPORT.md          # Module 7 Practical Task 7 output
└── requirements.txt
```

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
```

## Running the tests

```bash
# All 96 tests
python manage.py test

# A single module, e.g. permissions
python manage.py test employees.tests.test_permissions

# Verbose
python manage.py test -v 2
```

## Coverage (Module 10)

```bash
coverage run manage.py test
coverage report      # terminal summary, fails build if < 85% (see .coveragerc)
coverage html        # writes htmlcov/index.html for a browsable report
```
Current result: **96/96 passing, 97% coverage** (target ≥ 85%).

## Loading fixtures (Module 8)

```bash
python manage.py loaddata employees/fixtures/departments.json
python manage.py loaddata employees/fixtures/employees.json
python manage.py loaddata employees/fixtures/users.json
```
Contains 10 departments, 100 employees (5 flagged `is_manager=True`), and
3 role-based demo users (admin / HR / employee). Fixture users ship with
placeholder password hashes for data-shape purposes — use
`manage.py createsuperuser` or `set_password()` for a login-capable admin.

## Key testing patterns demonstrated

- **`APITestCase` + `APIClient`** for all API-layer tests, JWT auth via
  `rest_framework_simplejwt.tokens.AccessToken/RefreshToken`.
- **`unittest.mock.patch`** to isolate `send_mail`, `reportlab`, `qrcode`,
  and `requests.post` (external payroll) so tests run fast and offline,
  while still asserting call counts/arguments/exception propagation.
- **Custom Manager/QuerySet** (`EmployeeManager`, `EmployeeQuerySet`) with
  dedicated tests for chained querysets.
- **Role-based permission classes** (`IsAdminOrHRForWrite`,
  `IsOwnerOrElevated`, `IsAdminOrHR`) with a dedicated permission test
  suite covering Admin/HR/Employee matrices.
- **Query-count regression guards** using `CaptureQueriesContext` to catch
  N+1 issues in list/dashboard/search endpoints (Module 11).
