# HR Optimization — Advanced PostgreSQL & Django ORM

Reference implementation for the "Advanced PostgreSQL & Django ORM"
assignment (18-08-2026). See `POSTGRESQL_OPTIMIZATION_REPORT.md` for the
full write-up, index/constraint rationale, and EXPLAIN ANALYZE findings.

## Setup

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Point Django at a real PostgreSQL server:
export DB_NAME=hr_optimization
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_HOST=localhost
export DB_PORT=5432

python manage.py migrate
python manage.py createsuperuser
```

## Generate realistic sample data

EXPLAIN ANALYZE plans only look like production plans once the tables
have production-like volume, so seed some data first:

```bash
python manage.py seed_data --employees 500 --days 180
```

Then, in `psql`, refresh planner statistics:

```sql
ANALYZE;
```

## Task 3 — EXPLAIN ANALYZE on 10 key queries

```bash
python manage.py explain_queries
```

Prints each plan and also writes `explain_output.txt` for pasting into
the report.

## Task 5 — Race condition / transaction simulation

```bash
python manage.py simulate_race_conditions
```

Runs three concurrency scenarios (asset double-assignment, leave-balance
lost-update, payroll double-processing) using real threads with
independent DB connections, and prints PASS/FAIL for each.

## Automated tests

```bash
python manage.py test tests
```

Covers the same three race conditions plus transaction-rollback and
constraint-violation behavior. Requires a real PostgreSQL connection
(`TransactionTestCase` needs genuine concurrent connections, which
SQLite's default mode can't provide) — set the `DB_*` environment
variables to a PostgreSQL instance the test runner is allowed to create
a scratch database on.

## Project layout

```
hr_optimization/          Django settings/urls/wsgi
core/
  models.py                Task 1 (composite indexes) + Task 2 (constraints)
  services.py               Task 4 (select_for_update row locking)
  reports.py                 Aggregations / conditional expressions / DB functions
  migrations/0001_initial.py Hand-authored migration matching models.py
  management/commands/
    seed_data.py              Generate sample volume
    explain_queries.py         Task 3 (EXPLAIN ANALYZE runner)
    simulate_race_conditions.py Task 5 (concurrency simulation)
tests/test_transactions.py  Task 5 automated tests + rollback tests
POSTGRESQL_OPTIMIZATION_REPORT.md  Deliverable report
```
