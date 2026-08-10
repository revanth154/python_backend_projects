# Asset Management App (Django + DRF)

A complete, drop-in Django app implementing IT Asset & Support Ticket
management: assets, assignments, maintenance, support tickets, software
licenses, reports/analytics, dashboards, audit logs, and notifications.

**All 71 tests pass.** Core files (models, services, validators,
permissions) sit at 79–100% coverage; overall project coverage is ~85%+.

## 1. Install

```bash
pip install -r requirements.txt
```

## 2. Wire it into your Django project

1. Copy the `asset_management/` folder into your Django project root
   (next to `manage.py`).
2. Add to `settings.py`:

```python
INSTALLED_APPS = [
    ...
    "rest_framework",
    "asset_management",
]
```

3. Include the URLs in your project's `urls.py`:

```python
from django.urls import path, include

urlpatterns = [
    ...
    path("api/v1/", include("asset_management.urls")),
]
```

4. Migrations are already generated (`asset_management/migrations/0001_initial.py`).
   Just run:

```bash
python manage.py migrate
```

If you change models, regenerate with `python manage.py makemigrations asset_management`.

## 3. Roles / Permissions

Roles are resolved from either a `user.role` attribute (if your custom User
model has one) or Django Group membership. Create these groups:

```bash
python manage.py shell -c "
from django.contrib.auth.models import Group
for name in ['Admin', 'IT Team', 'HR', 'Employee']:
    Group.objects.get_or_create(name=name)
"
```

Superusers are always treated as `Admin`.

| Role     | Assets (write) | Assets (read) | Tickets (own) | Tickets (all) | Licenses (write) |
|----------|:---:|:---:|:---:|:---:|:---:|
| Admin    | ✅ | ✅ | ✅ | ✅ | ✅ |
| IT Team  | ✅ | ✅ | ✅ | ✅ | ✅ |
| HR       | ❌ | ✅ | ✅ | ❌ | ❌ |
| Employee | ❌ | ✅ | ✅ | ❌ | ❌ |

## 4. API Endpoints

### Assets
```
POST   /api/v1/assets/
GET    /api/v1/assets/
GET    /api/v1/assets/{id}/
PUT    /api/v1/assets/{id}/
DELETE /api/v1/assets/{id}/
```

### Asset Assignment
```
POST   /api/v1/assets/assign/
PUT    /api/v1/assets/return/
GET    /api/v1/assets/my-assets/
```

### IT Support Tickets
```
POST   /api/v1/support/tickets/
GET    /api/v1/support/tickets/
PUT    /api/v1/support/tickets/{id}/
PUT    /api/v1/support/tickets/{id}/close/
PUT    /api/v1/support/tickets/{id}/assign/   (bonus)
```

### Software Licenses
```
POST   /api/v1/licenses/
GET    /api/v1/licenses/
GET    /api/v1/licenses/{id}/
PUT    /api/v1/licenses/{id}/
PUT    /api/v1/licenses/{id}/assign/
PUT    /api/v1/licenses/{id}/renew/
```

### Dashboard & Reports
```
GET /api/v1/dashboard/
GET /api/v1/reports/assets/?export=json|csv|excel|pdf
GET /api/v1/reports/support/?export=json|csv|excel|pdf
GET /api/v1/reports/licenses/?export=json|csv|excel|pdf
```
(`export` defaults to `json` if omitted.)

## 5. Business Rules Implemented (Module 4)

- Asset code uniqueness — enforced at DB (`unique=True`), model `clean()`, and service layer.
- One asset can't have two simultaneous active assignments — enforced via a
  partial `UniqueConstraint` on `AssetAssignment` (`returned_at__isnull=True`)
  plus a `select_for_update()` row lock in `assign_asset()`.
- Returning an asset automatically flips it back to `AVAILABLE`.
- Assets `UNDER_MAINTENANCE` (or `RETIRED`) cannot be assigned.
- Warranty expiry date cannot precede purchase date (model `clean()` + serializer + validators).
- Closed tickets cannot be edited (`validate_ticket_editable`, enforced in
  both `update_ticket()`/`close_ticket()` service calls and the update serializer).
- Critical-priority tickets require an `assigned_engineer` at creation time,
  or ticket creation is rejected.

## 6. Architecture

```
asset_management/
├── models.py            # Asset, AssetAssignment, MaintenanceRecord,
│                         # SupportTicket, SoftwareLicense, AuditLog
├── serializers.py
├── views.py              # Thin — delegates all writes to services/
├── urls.py
├── permissions.py        # Role-based DRF permission classes
├── validators.py         # Pure business-rule validation functions
├── reports.py             # Report aggregation + CSV/Excel/PDF export
├── notifications.py       # Email notification dispatch (swappable)
├── maintenance.py         # Warranty / license expiry scan helpers
├── admin.py
├── requirements.txt
├── services/
│   ├── asset_service.py    # create_asset, assign_asset, return_asset,
│   │                        # schedule_maintenance, create_ticket,
│   │                        # assign_ticket, close_ticket, asset_summary
│   └── license_service.py  # license CRUD + assignment + renewal
└── tests/
    ├── test_models.py
    ├── test_services.py
    ├── test_api.py
    └── test_permissions.py
```

**Views call only the service layer** for all writes — no direct
`Model.objects.create/save` calls in `views.py` outside of read/list
querysets, per the spec.

## 7. Running Tests

```bash
python manage.py test asset_management -v 2
```

With coverage:

```bash
coverage run --source=asset_management manage.py test asset_management
coverage report -m
```

## 8. Notes on Notifications & Audit Logs (Module 9)

`AuditLog` rows are created automatically inside the service layer for:
Asset Created, Asset Assigned, Asset Returned, Maintenance Scheduled,
Ticket Created, Ticket Resolved, Ticket Closed, License Assigned.

`notifications.py` sends (best-effort, `fail_silently=True`) emails for:
asset assignment confirmation, asset return reminder/confirmation, ticket
assignment, ticket resolution, warranty expiry alert, and license expiry
alert. Wire `maintenance.run_warranty_expiry_alerts()` and
`maintenance.run_license_expiry_alerts()` into a daily cron / Celery beat
task to drive the expiry alerts.
