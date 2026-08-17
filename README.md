# Notification & Approval Workflow Module
**HRMS Backend — Sprint 8 / Day 28**

A centralized, pluggable Django + DRF app providing in-app notifications and
a dynamic, multi-level, role-based approval engine used by every HRMS
module: Leave, Attendance, Payroll, Recruitment, Performance, Assets.

## What's inside

```
hrms_notification_workflow/
├── manage.py                       # convenience entrypoint for standalone dev/test
├── config/                         # minimal Django project used only to run/test the app standalone
│   ├── settings.py
│   └── urls.py
├── notifications_workflow/         # <-- the actual reusable app
│   ├── models.py                   # Notification, NotificationTemplate, ApprovalWorkflow,
│   │                                #   ApprovalStep, ApprovalRequest, ApprovalHistory
│   ├── services.py                 # NotificationService + WorkflowEngine (core business logic)
│   ├── serializers.py
│   ├── permissions.py              # role-based / ownership permission classes
│   ├── views.py                    # REST endpoints, reports, dashboard
│   ├── urls.py
│   ├── admin.py
│   ├── migrations/
│   └── tests/                      # 70 tests, 95% coverage (see below)
├── requirements.txt
├── pytest.ini
└── .coveragerc
```

### Integrating into the real HRMS backend
This app is self-contained and framework-standard, so to use it in the
existing HRMS project:
1. Copy the `notifications_workflow/` package into the project.
2. Add `"notifications_workflow"` to `INSTALLED_APPS`.
3. Include its routes: `path("api/", include("notifications_workflow.urls"))`.
4. Run `python manage.py makemigrations notifications_workflow && python manage.py migrate`.
5. Other modules call `NotificationService.send(...)` / `WorkflowEngine.start(...)`
   directly (see below) instead of going through HTTP internally.

## Database design

| Model | Purpose |
|---|---|
| `NotificationTemplate` | Reusable, `str.format()`-style message templates keyed by `code` + `module` + `event`. |
| `Notification` | A single in-app notification belonging to exactly one user; read/unread with timestamp. |
| `ApprovalWorkflow` | A named, module-scoped, reusable approval workflow definition (e.g. "Leave Approval"). |
| `ApprovalStep` | An ordered step of a workflow; approver assigned by **role** (Django `Group`, for role-based approval) or by a specific **user**. |
| `ApprovalRequest` | A *running instance* of a workflow attached to a specific object in another module (e.g. `LeaveRequest #42`). Tracks `current_step` and `status`, and advances automatically. |
| `ApprovalHistory` | Immutable, append-only audit trail — one row per decision. `save()`/`delete()` raise `ValueError` on any attempted mutation of an existing row. |

> `ApprovalRequest` is an addition beyond the four workflow models named in
> the spec (`ApprovalWorkflow`, `ApprovalStep`, `ApprovalHistory` were
> listed) because a *definition* (workflow/steps) and a *running instance*
> attached to a real leave/asset/payroll record are different concerns —
> without it there would be nowhere to store "which step is this specific
> request on right now."

## REST API

### Notifications
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/notifications/` | Create a notification (staff only) |
| `GET` | `/api/notifications/` | List the current user's notifications (`?module=`, `?is_read=`) |
| `PUT` | `/api/notifications/read/{id}/` | Mark one notification read |
| `PUT` | `/api/notifications/read-all/` | Mark all of the current user's notifications read |
| `GET` | `/api/notifications/unread-count/` | Unread count for the current user |
| `GET/POST/PUT/DELETE` | `/api/notification-templates/` | Manage templates (staff only) |

### Approval workflow
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/approval/start/` | Start a workflow instance: `{workflow_id, module, reference_type, reference_id}` |
| `PUT` | `/api/approval/approve/{id}/` | Approve the current step: `{remarks}` |
| `PUT` | `/api/approval/reject/{id}/` | Reject the current step: `{remarks}` |
| `GET` | `/api/approval/requests/` | Browse approval requests relevant to the current user (or all, if staff) with embedded history |
| `GET/POST/PUT/DELETE` | `/api/approval/workflows/` | Manage workflow definitions (staff only to write) |
| `GET/POST/PUT/DELETE` | `/api/approval/steps/` | Manage workflow steps (staff only to write) |

### Reports
| Endpoint | Returns |
|---|---|
| `GET /api/reports/pending-approvals/?module=` | Pending approval counts by module |
| `GET /api/reports/notification-summary/?user_id=` | Notification totals/unread by module |
| `GET /api/reports/approval-turnaround/?module=` | Average approval turnaround time (hours) |

### Dashboard
`GET /api/dashboard/` returns:
```json
{
  "pending_approvals_for_me": 3,
  "todays_notifications": 5,
  "workflow_status": [{"status": "pending", "count": 3}, ...],
  "approval_analytics": {"total_requests": 10, "approved": 6, "rejected": 1, "pending": 3}
}
```

## Business rules enforced

- A `Notification` always belongs to exactly one user (`ForeignKey`, `CASCADE`).
- Notifications can be marked read/unread; read sets a `read_at` timestamp, is idempotent.
- `ApprovalStep.clean()` requires either `approver_role` or `approver_user`, enabling
  role-based approval (via Django `Group`) alongside specific-user approval.
- `WorkflowEngine` supports any number of ordered steps (multi-level approval).
- Approving the last step auto-completes the request (`status=approved`,
  `completed_at` set) and notifies the requester; approving a non-final step
  auto-advances `current_step` and notifies the next step's approvers —
  workflow status updates automatically, with no manual bookkeeping required.
- Only the assigned role's members, the assigned user, or a superuser may
  approve/reject a step (`WorkflowEngine._is_authorized`); unauthorized
  attempts raise `WorkflowEngineError` → HTTP 400.
- `ApprovalHistory` rows are immutable: any `save()` on an existing row or
  any `delete()` raises `ValueError`. History is created only by the engine.
- A duplicate `ApprovalRequest` cannot be started while one is already
  pending for the same `(module, reference_type, reference_id)`.

## Testing

70 tests across models, the `WorkflowEngine`/`NotificationService`
services, REST APIs, permissions, reports, and the dashboard.

```bash
pip install -r requirements.txt
python manage.py makemigrations notifications_workflow
python manage.py migrate
coverage run -m pytest
coverage report -m
```

Latest run: **70 passed**, **95% coverage** (threshold in `.coveragerc` is
`fail_under = 90`).

## Notes / assumptions

- Role-based approval uses Django's built-in `auth.Group` as "role" — swap
  for a custom `Role` model if the HRMS project already has one.
- `NotificationTemplate` rendering uses plain `str.format()` placeholders
  (e.g. `"Hi {employee_name}, ..."`) for simplicity; swap for Django
  templates if richer formatting is needed later.
- `config/` (settings/urls/manage.py) is only there so this module can be
  run and tested standalone — drop it when merging into the main HRMS
  project, which already has its own settings and URLconf.
