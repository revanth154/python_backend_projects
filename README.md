# HRMS — Advanced Django ORM, Query Optimization & Database Design

Implements the 5-task brief dated 31-08-2026 (Critical priority).

## Contents

```
hrms/
  models.py            Task 3 (constraints) + Task 5 (indexes)
  queries_task1.py      Task 1 — 5 advanced queryset APIs
  queries_task2.py      Task 2 — single N+1-free analytics query
  api_views.py, urls.py DRF wiring for Task 1 endpoints
  admin.py
  tests/test_query_counts.py   proves every endpoint issues 1 query
  migrations/0001_initial.py
hrms_project/            minimal Django project (settings/urls/wsgi)
manage.py
requirements.txt
ADVANCED_ORM_REPORT.md   Task 1, 2, 3, 4 write-up
DATABASE_INDEX_REPORT.md Task 5 write-up
```

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Point at your PostgreSQL instance (defaults shown):
export DB_NAME=hrms DB_USER=hrms DB_PASSWORD=hrms DB_HOST=localhost DB_PORT=5432

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Running the query-count regression tests

```bash
python manage.py test hrms.tests.test_query_counts -v 2
```

For local query-count checks without a running PostgreSQL service, use the
in-memory SQLite test backend:

```bash
# PowerShell
$env:DJANGO_TEST = "1"
python manage.py test hrms.tests.test_query_counts -v 2
```

These use `assertNumQueries(1)` on every Task 1 / Task 2 queryset — if
someone later removes a `select_related`/`Subquery`/`Exists` and
reintroduces an N+1, this test suite fails immediately in CI.

> Note: this suite was validated during development against SQLite for fast
> structural checks (query *count*), and the model layer was migration-
> checked (`makemigrations`) cleanly. Run `EXPLAIN (ANALYZE, BUFFERS)` on the
> Task 4 queries against a real PostgreSQL instance with representative data
> volume before trusting the reports' execution-time figures verbatim — see
> "How this was validated" in `DATABASE_INDEX_REPORT.md`.

## Endpoints (Task 1 & 2)

| Method | Path | Task |
|---|---|---|
| GET | `/api/employees/no-attendance/` | 1 |
| GET | `/api/employees/pending-leave/` | 1 |
| GET | `/api/employees/latest-salary/` | 1 |
| GET | `/api/employees/latest-performance/` | 1 |
| GET | `/api/employees/overdue-tasks/` | 1 |
| GET | `/api/analytics/employees/?window_days=90` | 2 |

## Reports

- `ADVANCED_ORM_REPORT.md` — Task 1 queryset writeups, Task 2 optimization
  rationale, Task 3 constraint table, and the Task 4 log of 20 expensive
  queries (problem → query count → exec time → optimization → result).
- `DATABASE_INDEX_REPORT.md` — Task 5 index-by-index justification, plus a
  list of indexes deliberately *not* added and why.
