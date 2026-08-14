# HRMS Project & Task Management Module

Django + Django REST Framework implementation for HRMS Backend Sprint 7.

## Setup

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py makemigrations projects
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## APIs

- `/api/projects/`
- `/api/sprints/`
- `/api/tasks/`
- `/api/subtasks/`
- `/api/tasks/{id}/status/`
- `/api/tasks/{id}/comments/`
- `/api/tasks/{id}/attachments/`
- `/api/tasks/{id}/timelog/`
- `/api/reports/sprint/{id}/burndown/`
- `/api/reports/team-workload/`
- `/api/reports/time-tracking/`

## Notes

This is a backend starter implementation covering the requested core models, CRUD APIs, business-rule validation, Kanban status, progress, burndown data, workload, and time tracking. PDF/Excel/CSV report exporters and 90% coverage should be completed/verified against the exact HRMS project's existing authentication and employee models before production deployment.
