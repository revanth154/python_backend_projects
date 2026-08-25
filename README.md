# HRMS Layered Architecture — Reference Scaffold

This package is a working reference implementation of the target
architecture described in `ARCHITECTURE_REFACTOR_REPORT.md`:

```
API View → Serializer → Service Layer → Repository/Query Layer → Django ORM → PostgreSQL
```

covering all six requested modules: **Employee, Leave, Attendance, Payroll,
Recruitment, Asset Management** — plus a shared `common/` package.

## No source project was provided

This conversation didn't include an existing HRMS codebase, so this is a
clean-room implementation of the pattern with realistic business logic,
not a line-by-line refactor of code that doesn't exist here. Read
`ARCHITECTURE_REFACTOR_REPORT.md` section 6, "How to Apply This to Your
Actual HRMS," for the module-by-module migration process.

## Layout

```
common/            # shared base classes, exceptions, date/money utils
employee/
leave/
attendance/
payroll/
recruitment/
assets/
  ├── models.py
  ├── serializers.py
  ├── views.py
  ├── services/
  ├── queries/
  ├── validators/
  └── utils/
tests/             # example service-layer unit tests
ARCHITECTURE_REFACTOR_REPORT.md
```

## Wiring into a Django project

1. Copy these app folders into your Django project root (or your apps
   package) and add each to `INSTALLED_APPS`:
   `common` doesn't need to be an installed app (no models) — just make it
   importable.
2. `employee.Employee` and `employee.Department` are the FK targets other
   apps reference by string (`"employee.Employee"`) — keep that app label
   or update the string references throughout.
3. Register the shared exception handler in `settings.py`:
   ```python
   REST_FRAMEWORK = {
       "EXCEPTION_HANDLER": "common.utils.exception_handler.hrms_exception_handler",
   }
   ```
4. Wire up `urls.py` with DRF routers per module, e.g.:
   ```python
   router.register("employees", EmployeeViewSet, basename="employee")
   router.register("leave-requests", LeaveRequestViewSet, basename="leave-request")
   router.register("attendance", AttendanceViewSet, basename="attendance")
   router.register("payroll-runs", PayrollRunViewSet, basename="payroll-run")
   router.register("applications", ApplicationViewSet, basename="application")
   router.register("assets", AssetViewSet, basename="asset")
   router.register("asset-assignments", AssetAssignmentViewSet, basename="asset-assignment")
   ```
5. Run `python manage.py makemigrations && python manage.py migrate`.
6. Run `python manage.py test tests` to confirm the example service tests pass.

## Design rules to keep intact as you extend this

- **Views never touch the ORM directly** — they call a query class for
  reads and a service class for writes.
- **Services never import from `views.py`** — dependency direction is
  one-way (view → service), never the reverse.
- **Validators raise, they don't return booleans** — callers don't need
  `if not valid: raise` boilerplate; `BaseValidator.require()` does it.
- **Cross-module calls go through the other module's service or query
  class**, never through direct model writes — this is what keeps app
  boundaries real instead of aspirational.
