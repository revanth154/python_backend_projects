# Enterprise HRMS Backend

A modular Human Resource Management System REST API built with **Django REST Framework** and **PostgreSQL**.

> **Status note:** this scaffold was generated as a complete, runnable project structure —
> models, serializers, viewsets, JWT auth, RBAC, pagination/filtering/search/ordering,
> a standard response envelope, base test suites, and report exports (CSV/Excel/PDF) are
> all wired up. It has **not** been executed against a live PostgreSQL instance or measured
> for coverage in this environment — run the steps in `docs/INSTALLATION.md` to bring it up,
> then run migrations and the test suite yourself before treating it as submission-ready.

## Modules

- Employees
- Departments
- Attendance
- Leave
- Payroll
- Recruitment
- Documents
- Performance
- Assets
- Projects
- Notifications
- Authentication (JWT, custom User + roles)
- Dashboard (aggregated analytics)
- Reports (CSV / Excel / PDF export)

## Tech Stack

- Django 5 + Django REST Framework
- PostgreSQL
- SimpleJWT (JWT authentication)
- django-filter (filtering/search/ordering)
- drf-yasg (Swagger / ReDoc API docs)
- openpyxl + reportlab (Excel / PDF report generation)
- pytest-django + coverage

## Quick Start

See [`docs/INSTALLATION.md`](docs/INSTALLATION.md) for full setup steps.

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in DB credentials
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

API docs (once running): `http://localhost:8000/swagger/`

## Architecture

Every module follows the same layered pattern:

```
apps/<module>/
  models.py       # PostgreSQL schema for this module
  serializers.py  # validation + representation
  views.py        # ViewSet (extends core.mixins.StandardModelViewSet)
  urls.py         # DRF router
  admin.py
  tests.py
```

Shared, reusable pieces live in `core/`:
- `core/pagination.py` — standard page-number pagination + response shape
- `core/permissions.py` — role-based permission classes (Admin / HR / Manager / Owner)
- `core/exceptions.py` — global exception handler → standard error envelope
- `core/response.py` — `success_response()` / `error_response()` helpers
- `core/mixins.py` — `StandardModelViewSet` (pagination + filter + search + ordering wired once)
- `core/services.py` — cross-module business logic (payroll math, leave balances)

## Standard API Response Format

Success:
```json
{"success": true, "message": "Success", "data": {...}}
```

Paginated list:
```json
{"success": true, "count": 42, "total_pages": 3, "current_page": 1, "next": "...", "previous": null, "results": [...]}
```

Error:
```json
{"success": false, "error": {"code": 400, "message": "...", "details": {...}}}
```

## Roles & Permissions

| Role     | Access |
|----------|--------|
| ADMIN    | Full access to all modules |
| HR       | Manage employees, payroll, leave approvals, recruitment, reports |
| MANAGER  | Approve leave/attendance for direct reports, manage assigned projects |
| EMPLOYEE | Read-only on most modules, full access to own records (leave, attendance, documents) |

## Reports

CSV / Excel / PDF exports are available at:
- `GET /api/v1/reports/employees/<csv|excel|pdf>/`
- `GET /api/v1/reports/attendance/<csv|excel|pdf>/`
- `GET /api/v1/reports/payroll/<csv|excel|pdf>/`

## Testing

```bash
pytest --cov=apps --cov-report=html
```

Coverage report is written to `htmlcov/index.html`.

## Documentation Index

- [API Documentation](docs/API_DOCUMENTATION.md)
- [ER Diagram](docs/ER_DIAGRAM.md)
- [Database Schema (SQL)](docs/DATABASE_SCHEMA.sql)
- [Installation Guide](docs/INSTALLATION.md)
- [Folder Structure](docs/FOLDER_STRUCTURE.md)
- [Postman Collection](postman/HRMS_Collection.postman_collection.json)
