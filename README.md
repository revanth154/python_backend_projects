# Leave Management System (Django + DRF)

A complete backend implementation of an employee leave management system,
covering database design, workflow, REST APIs, business rules, service
layer, search/filters, calendar, reports/analytics, exports, notifications,
audit logs, and a 90%+ covered test suite.

## Project layout

```
hrms/
├── manage.py
├── requirements.txt
├── hrms_project/            # Django project (settings, root urls, wsgi)
├── accounts/                # Minimal Employee/Department models the leave
│                             # module is built on (id, department, manager,
│                             # role: EMPLOYEE/MANAGER/HR/ADMIN)
└── leave_management/
    ├── models.py             # LeaveType, LeaveBalance, LeaveRequest,
    │                         # AuditLog, Notification (Module 1 + 10)
    ├── serializers.py
    ├── views.py              # Views call ONLY LeaveService methods
    ├── urls.py
    ├── services/
    │   └── leave_service.py  # Module 5: all business logic lives here
    ├── permissions.py        # Employee / Manager / HR / Admin roles
    ├── filters.py            # Module 6: search & filters
    ├── validators.py         # Module 4: business rule validators
    ├── admin.py
    ├── reports.py            # Module 8 analytics + Module 9 PDF/Excel/CSV export
    ├── notifications.py      # Module 10: in-app notifications
    ├── utils.py
    ├── management/commands/seed_leave_types.py
    └── tests/
        ├── factories.py           (shared test fixtures - not required by spec, added for DRY tests)
        ├── test_models.py
        ├── test_services.py
        ├── test_api.py
        ├── test_permissions.py
        └── test_reports_and_calendar.py  (Module 7/8/9 coverage)
```

> Note on Module 5 vs Module 12: the spec's Module 5 explicitly names the
> path `leave_management/services/leave_service.py`, while Module 12's
> folder tree shows a flat `services.py`. This project follows Module 5's
> explicit path and exposes it the same way a flat file would via
> `leave_management/services/__init__.py` (`from leave_management.services
> import LeaveService`), so both are effectively satisfied.

## Setup

```bash
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_leave_types      # loads CL, SL, EL, WFH, ML, PL, COMP
python manage.py runserver
```

To create employees: create Django `User`s (e.g. via admin or
`createsuperuser`), then create matching `accounts.Employee` records with
the correct `role` (`EMPLOYEE`, `MANAGER`, `HR`, `ADMIN`), `department`, and
`manager`.

## Running tests / coverage

```bash
coverage run --source='leave_management' manage.py test leave_management
coverage report -m
```

Current run: **77 tests, 94% coverage** on the `leave_management` app.

## API summary

### Employee
| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/leaves/apply/` | Apply for leave |
| GET | `/api/v1/leaves/my-leaves/` | List my leave requests (supports filters) |
| GET | `/api/v1/leaves/my-balance/?year=` | My leave balance summary |
| PUT | `/api/v1/leaves/{id}/cancel/` | Cancel my own leave request |

### Manager
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/leaves/pending/` | Pending requests for my team |
| PUT | `/api/v1/leaves/{id}/approve/` | Manager-level approval |
| PUT | `/api/v1/leaves/{id}/reject/` | Manager-level rejection |

### HR / Admin
| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/leaves/` | All leave requests (filterable) |
| GET | `/api/v1/leaves/report/?year=&department=` | Company/department analytics |
| PUT | `/api/v1/leaves/{id}/final-approve/` | HR final approval (deducts balance) |

### Calendar & Dashboard (Module 7)
- `GET /api/v1/leaves/calendar/monthly/?year=&month=`
- `GET /api/v1/leaves/calendar/team/?year=&month=`
- `GET /api/v1/leaves/calendar/upcoming/`
- `GET /api/v1/leaves/calendar/on-leave-today/`
- `GET /api/v1/leaves/dashboard/`

### Exports (Module 9)
- `GET /api/v1/leaves/export/transactions.csv`
- `GET /api/v1/leaves/export/history/{employee_code}.pdf`
- `GET /api/v1/leaves/export/approval-report.pdf`
- `GET /api/v1/leaves/export/annual-register.xlsx`
- `GET /api/v1/leaves/export/department-summary.xlsx`

### Filtering (Module 6)
`GET /api/v1/leaves/?status=Approved|Pending|...&employee=EMP001&leave_type=SL&year=2026&department=ENG&manager=MGR001&start_date_after=&start_date_before=`

## Business rules implemented (Module 4)

- Leave cannot start in the past, unless applied by HR/Admin (`is_hr_override`).
- End date must be `>=` start date.
- Leave balance must be sufficient (checked against `LeaveBalance.remaining_days`).
- No overlapping active (pending/approved) leave requests per employee.
- Weekends/holidays excluded from `total_days` by default, configurable via
  `settings.LEAVE_POLICY` (`COUNT_WEEKENDS_AS_LEAVE`, `COUNT_HOLIDAYS_AS_LEAVE`, `WEEKEND_DAYS`).
- Requested days cannot exceed the leave type's `annual_quota`.
- Cancelling an **approved** leave restores the balance; cancelling a
  request that was never approved leaves the balance untouched (nothing was deducted yet).
- Approved leave requests cannot be approved/edited again; only cancellation is allowed.

## Workflow (Module 2)

```
Employee applies -> Manager review (approve/reject) -> HR review (final-approve/reject)
                                                            |
                                                 Approved -> Leave Balance deducted
                                                 Rejected -> no balance change
Cancel (by employee or HR) at any point prior to it being CANCELLED/REJECTED
    -> if it had been HR-approved, balance is restored
```

## Design notes / assumptions

- `Employee` and `Department` live in a small `accounts` app since the spec
  references `employee`/`manager`/`department` fields but doesn't define
  their model; this keeps the project runnable standalone.
- Leave requests move through `PENDING -> MANAGER_APPROVED -> APPROVED`
  (or `REJECTED`/`CANCELLED` at any point beforehand), matching the two-step
  Manager -> HR review in Module 2.
- Balance is deducted at **final HR approval** (not at apply time), and
  restored only if it had actually been deducted (i.e. cancelling a
  merely-pending request is a no-op on the balance) - this satisfies "leave
  balance must be available" (checked at apply time against current
  remaining days) while keeping "cancelled leave restores balance" correct.
- PDF export uses `reportlab` and Excel export uses `openpyxl` if installed;
  both gracefully fall back to plain text/CSV if the optional dependency is
  missing, so the app still runs with just Django + DRF installed.
