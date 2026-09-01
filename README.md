# HRMS API Reliability & Error Handling

Drop-in Django/DRF module implementing the six tasks from the
**Advanced API Reliability & Error Handling** ticket (19-08-2026, Critical).

**Start here:** [`API_RELIABILITY_REPORT.md`](./API_RELIABILITY_REPORT.md) —
the full deliverable, covering all six tasks, the 50-API contract review, and
integration steps.

## Quick tour

| Task | Where |
|---|---|
| 1. Global exception handling | `core/exception_handler.py` |
| 2. Business error codes | `core/error_codes.py` |
| 3. Idempotency | `core/idempotency.py`, `core/models.py` |
| 4. Concurrency safety | `examples/*.py` (`select_for_update`), tested in `tests/test_concurrency.py` |
| 5. API validation | `tests/test_validation.py` |
| 6. Contract review of 50 APIs | `API_RELIABILITY_REPORT.md` §7 |

## Install into an existing HRMS project

```bash
cp -r core/ /path/to/hrms_project/core
# apply settings_snippet.py changes to your real settings.py
python manage.py makemigrations core
python manage.py migrate
pip install -r requirements.txt
pytest tests/ -v
```

See §10 of the report for the full step-by-step.
