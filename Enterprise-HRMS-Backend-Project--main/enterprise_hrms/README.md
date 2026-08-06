# Enterprise HRMS

A modular Human Resource Management System built with **Django 5** and **Django REST Framework**, covering authentication, employees, departments, attendance, leave workflow, payroll, documents, reports, dashboard, and audit logging.

## Project Overview

Enterprise HRMS exposes a versioned REST API (`/api/v1/`) organized into independent Django apps, one per business domain. Every list endpoint supports **search, filtering, ordering, and pagination**. Authentication is **JWT-based** with refresh tokens and blacklisting on logout. Access is **role-based** (`admin`, `hr`, `manager`, `employee`) with object-level checks where relevant (e.g. a document belongs to its employee, a leave request routes through the requester's manager).

Key modules:

| Module | Highlights |
|---|---|
| Authentication | Register, JWT login/refresh/logout, change password, token blacklisting |
| Employees | Full CRUD, unique employee ID/email/phone, salary/date filters |
| Departments | CRUD, employee count, department statistics (avg salary, active count) |
| Attendance | Mark/monthly/report endpoints, one record per employee per day |
| Leave Management | Apply → Manager approval → HR approval → Approved/Rejected |
| Payroll | Auto-computed net salary, PDF salary slip, monthly report |
| Documents | Upload/download/delete/list with extension & size validation |
| Reports | Employee/Department/Attendance/Payroll reports in CSV, Excel, PDF |
| Dashboard | Aggregate counts: employees, departments, today's attendance, pending leaves, payroll this month, recent employees |
| Audit Logs | Tracks login/logout, employee/department CRUD, leave approvals, payroll generation, document actions |
| Notifications | Per-user notifications with mark-as-read |

## Installation

### Prerequisites
- Python 3.11+
- pip / virtualenv

### Steps

```bash
# 1. Clone / unzip the project, then enter it
cd enterprise_hrms

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# edit .env as needed (SECRET_KEY, DB settings, etc.)

# 5. Apply migrations
python manage.py migrate

# 6. Create an admin/superuser
python manage.py createsuperuser

# 7. (Optional) load sample departments
python manage.py loaddata fixtures/sample_data.json

# 8. Run the development server
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/api/v1/`.
Interactive docs: `http://127.0.0.1:8000/swagger/` and `http://127.0.0.1:8000/redoc/`.
Django admin: `http://127.0.0.1:8000/admin/`.

### Running tests

```bash
python manage.py test

# with coverage
pip install coverage
coverage run --source='.' manage.py test
coverage report --omit="*/migrations/*,manage.py,config/*,*/tests.py"
```

## Database Setup

By default the project uses **SQLite** (zero-config, file `db.sqlite3`), which is perfect for local development and evaluation. To use PostgreSQL/MySQL in production, set these in `.env`:

```
DB_ENGINE=django.db.backends.postgresql
DB_NAME=hrms_db
DB_USER=hrms_user
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=5432
```

Then install the relevant driver (`psycopg2-binary` for Postgres, `mysqlclient` for MySQL) and re-run `python manage.py migrate`.

### Core Tables

- `users` — custom auth user with `role` (admin/hr/manager/employee)
- `employees` — employee master data, linked to `users` (optional) and `departments`
- `departments` — department master data, with a `manager` FK to `employees`
- `attendance` — one row per employee per date, unique constraint enforced
- `leave_requests` — leave applications with a 4-stage status workflow
- `payroll` — one row per employee per month/year, net salary auto-computed
- `documents` — uploaded employee files (resume, Aadhaar, PAN, certificates)
- `audit_logs` — append-only action trail
- `notifications` — per-user notification inbox

## ER Diagram

```
 ┌────────────┐        ┌───────────────┐        ┌────────────┐
 │   User     │1      1│   Employee    │1      *│ Department │
 │────────────│◄───────│───────────────│───────►│────────────│
 │ id         │        │ id            │        │ id         │
 │ username   │        │ employee_id   │        │ name       │
 │ email      │        │ first_name    │        │ code       │
 │ role       │        │ last_name     │        │ manager_id │─┐
 │ phone      │        │ email         │        │ description│ │(FK -> Employee)
 └────────────┘        │ phone         │        └────────────┘ │
                        │ dob           │                      │
                        │ gender        │◄─────────────────────┘
                        │ department_id │
                        │ designation   │
                        │ salary        │
                        │ joining_date  │
                        │ status        │
                        └───────┬───────┘
                                │ 1
             ┌──────────────────┼───────────────────┬───────────────────┐
             │ *                │ *                 │ *                 │ *
     ┌───────▼──────┐   ┌───────▼────────┐  ┌────────▼───────┐  ┌────────▼───────┐
     │ Attendance   │   │ LeaveRequest   │  │   Payroll      │  │   Document     │
     │──────────────│   │────────────────│  │────────────────│  │────────────────│
     │ id           │   │ id             │  │ id             │  │ id             │
     │ employee_id  │   │ employee_id    │  │ employee_id    │  │ employee_id    │
     │ date         │   │ leave_type     │  │ month / year   │  │ document_type  │
     │ check_in     │   │ reason         │  │ basic_salary   │  │ file           │
     │ check_out    │   │ start/end_date │  │ allowances     │  │ uploaded_at    │
     │ status       │   │ status         │  │ deductions     │  └────────────────┘
     └──────────────┘   │ approved_by_*  │  │ net_salary     │
                         └────────────────┘  └────────────────┘

     ┌────────────┐                     ┌────────────────┐
     │ AuditLog   │  * ---- 1  User     │ Notification   │  * ---- 1  User
     │────────────│                     │────────────────│
     │ user_id    │                     │ recipient_id   │
     │ action     │                     │ title / message│
     │ description│                     │ is_read        │
     │ timestamp  │                     └────────────────┘
     └────────────┘
```

## Folder Structure

```
enterprise_hrms/
├── accounts/            # Custom User model, JWT auth views
├── employees/           # Employee CRUD, filters, validation
├── departments/         # Department CRUD, stats
├── attendance/          # Attendance marking & reports
├── leave_management/    # Leave application + approval workflow
├── payroll/             # Payroll CRUD, PDF salary slips
├── documents/           # Document upload/download/delete
├── reports/             # CSV / Excel / PDF report generation
├── audit_logs/          # Audit trail model, middleware, utils
├── notifications/       # Per-user notifications
├── dashboard/           # Aggregate dashboard stats
├── api/                 # Shared DRF building blocks
│   ├── serializers.py
│   ├── permissions.py
│   ├── pagination.py
│   ├── validators.py
│   ├── exceptions.py
│   ├── responses.py
│   └── urls.py
├── config/               # Django project settings, root urls, wsgi/asgi
├── fixtures/             # Seed/sample data
├── media/                # Uploaded files (gitignored)
├── requirements.txt
├── manage.py
├── .env.example
└── README.md
```

## API Documentation

Full interactive documentation is served at `/swagger/` and `/redoc/` once the server is running. Summary of the main endpoint groups:

### Auth (`/api/v1/auth/`)
| Method | Endpoint | Description |
|---|---|---|
| POST | `register/` | Create a new user |
| POST | `login/` | Obtain JWT access + refresh tokens |
| POST | `refresh/` | Refresh an access token |
| POST | `logout/` | Blacklist a refresh token |
| POST | `change-password/` | Change the authenticated user's password |

### Employees (`/api/v1/employees/`)
Standard CRUD (`GET/POST/PUT/PATCH/DELETE`), plus `?search=`, `?ordering=`, `?department=`, `?status=`, `?min_salary=`, `?max_salary=`, `?joined_after=`, `?joined_before=`.

### Departments (`/api/v1/departments/`)
CRUD plus:
- `GET /departments/{id}/employee-count/`
- `GET /departments/statistics/`

### Attendance (`/api/v1/attendance/`)
CRUD plus:
- `POST /attendance/mark/`
- `GET /attendance/monthly/?employee=&month=&year=`
- `GET /attendance/report/`

### Leave Management (`/api/v1/leaves/`)
CRUD plus workflow actions:
- `POST /leaves/{id}/manager-approve/`
- `POST /leaves/{id}/manager-reject/`
- `POST /leaves/{id}/hr-approve/`
- `POST /leaves/{id}/hr-reject/`

### Payroll (`/api/v1/payroll/`)
CRUD plus:
- `GET /payroll/{id}/salary-slip/` → PDF download
- `GET /payroll/monthly-report/?month=&year=`

### Documents (`/api/v1/documents/`)
CRUD (multipart upload) plus:
- `GET /documents/{id}/download/`

### Reports (`/api/v1/reports/`)
- `GET /reports/employee/?export=csv|excel|pdf`
- `GET /reports/department/?export=...`
- `GET /reports/attendance/?export=...&month=&year=`
- `GET /reports/payroll/?export=...&month=&year=`

### Dashboard (`/api/v1/dashboard/`)
- `GET /dashboard/` → totals, today's attendance, pending leaves, payroll this month, recent employees

### Audit Logs (`/api/v1/audit-logs/`)
- `GET /audit-logs/` (admin only, read-only)

### Notifications (`/api/v1/notifications/`)
CRUD plus:
- `POST /notifications/{id}/mark-read/`

## API Collection

A ready-to-import Postman-style collection isn't bundled by default; the quickest way to explore every endpoint is the Swagger UI at `/swagger/`, which lets you authenticate with a JWT (`Authorize` button, `Bearer <access_token>`) and try each request interactively.

## Security Notes

- JWT auth via `djangorestframework-simplejwt`, with refresh-token rotation and blacklisting
- Role-based permissions (`api/permissions.py`): `IsAdmin`, `IsHR`, `IsManager`, `IsAdminOrHR`, `IsOwnerOrAdminHR`, `IsManagerOfEmployee`
- Object-level checks on documents (owner or admin/hr) and leave approvals (manager scoped to their department)
- File upload validation: extension allow-list and max size (see `api/validators.py`, `settings.ALLOWED_DOCUMENT_EXTENSIONS`)
- Centralized input validation for employee uniqueness, salary positivity, leave date ranges, and one-attendance-per-day
- Global throttling (`DEFAULT_THROTTLE_RATES`) on the DRF layer

## Testing

Each app ships with a `tests.py` covering models, API behavior, and permissions (34 tests total, ~87% coverage on application code). Run the full suite with:

```bash
python manage.py test
```
