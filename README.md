# Performance Management Module

A Django + Django REST Framework implementation of the Performance module
described in the business requirements: KPI/OKR management, goal
assignment, self/manager/HR review workflow, final rating calculation,
promotion/increment recommendations, reports & analytics, dashboard,
notifications/audit logs, and tests (94% coverage on `performance/`).

## Project layout

```
manage.py
config/                 Django project settings/urls (minimal, wire into your real project)
employees/              Minimal Employee/Department models the performance app depends on
performance/
├── models.py           PerformanceCycle, Goal, PerformanceReview, AuditLog
├── serializers.py
├── views.py             Request validation + service calls only
├── urls.py
├── services.py          All business logic (create_cycle, assign_goal, submit_self_review,
│                        manager_review, hr_review, calculate_final_rating,
│                        recommend_increment, recommend_promotion, ...)
├── permissions.py       Employee / Manager / HR / Admin role permissions
├── validators.py        Business rule validators (weightage total, cycle active, etc.)
├── reports.py           Report data builders + PDF/Excel/CSV exporters
├── analytics.py         Dashboard + report API views
├── notifications.py     Notification + audit log helpers
├── admin.py
└── tests/
    ├── factories.py
    ├── test_models.py
    ├── test_services.py
    ├── test_api.py
    ├── test_permissions.py
    └── test_reports_and_dashboard.py
```

## Setup

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

To use in your existing project instead of the bundled `config`/`employees`
apps: copy the `performance/` folder into your project, add `"performance"`
and `"rest_framework"` to `INSTALLED_APPS`, include `performance.urls` in
your root URLconf, and set:

```python
PERFORMANCE_EMPLOYEE_MODEL = "yourapp.Employee"
PERFORMANCE_DEPARTMENT_MODEL = "yourapp.Department"
```

Your Employee model needs `manager` (self FK) and `department` (FK)
relations and a `role` field (or adjust `permissions.py`'s role helpers to
match your schema).

## Running tests

```bash
python manage.py test performance
# or with coverage:
coverage run --source=performance manage.py test performance
coverage report -m
```

57 tests, 94% coverage on the `performance` package.

## Business rules implemented (Module 4)

- Only active performance cycles accept reviews.
- Goal weightage cannot exceed 100% per employee/cycle.
- Employees can edit only their own self-review.
- Managers can only review their direct reports.
- HR performs final approval.
- Final rating is locked once a review is `Completed`.
- Increment percentage is constrained to 0–30%.
- Promotion is only recommended at a final rating >= 4.5/5.

## Final rating formula (Module 6)

```
Final Rating = (Self Rating x 20%) + (Manager Rating x 60%) + (Goal Achievement x 20%)
```

Goal achievement is the weighted average of each goal's achieved/target
ratio (capped at 100%), normalized to a 0–5 scale before weighting.

## REST API (Module 3)

```
POST   /api/v1/performance/cycles/
GET    /api/v1/performance/cycles/
PUT    /api/v1/performance/cycles/{id}/
DELETE /api/v1/performance/cycles/{id}/

POST   /api/v1/performance/goals/
GET    /api/v1/performance/goals/
PUT    /api/v1/performance/goals/{id}/
DELETE /api/v1/performance/goals/{id}/

POST   /api/v1/performance/reviews/self/
PUT    /api/v1/performance/reviews/{id}/manager/
PUT    /api/v1/performance/reviews/{id}/hr/
GET    /api/v1/performance/reviews/

GET    /api/v1/performance/reports/employee/{employee_id}/{cycle_id}/[?export_format=csv|excel|pdf]
GET    /api/v1/performance/reports/department/{department_id}/{cycle_id}/
GET    /api/v1/performance/reports/company/{cycle_id}/
GET    /api/v1/performance/dashboard/
```

## Notes / assumptions

- `notifications.send_notification` logs by default — wire it to your real
  email/push backend.
- Report PDF/Excel export requires `reportlab` / `openpyxl` (in
  `requirements.txt`).
- The bundled `employees` app is intentionally minimal so the module is
  runnable standalone; swap in your real HR app via the two settings above.
