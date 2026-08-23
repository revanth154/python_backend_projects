# API Documentation

Base URL: `http://localhost:8000/api/v1/`

Interactive docs (once the server is running): `/swagger/` and `/redoc/`.

## Authentication

| Method | Endpoint | Description |
|--------|----------|--------------|
| POST | `/api/v1/auth/register/` | Create a new user |
| POST | `/api/v1/auth/login/` | Obtain JWT access + refresh tokens |
| POST | `/api/v1/auth/refresh/` | Refresh an access token |
| GET | `/api/v1/auth/me/` | Current authenticated user |
| POST | `/api/v1/auth/change-password/` | Change password |

All protected endpoints require:
```
Authorization: Bearer <access_token>
```

## Standard Response Envelope

Success: `{"success": true, "message": "...", "data": ...}`
List (paginated): `{"success": true, "count": N, "total_pages": N, "current_page": N, "next": ..., "previous": ..., "results": [...]}`
Error: `{"success": false, "error": {"code": 400, "message": "...", "details": ...}}`

## Modules

### Employees — `/api/v1/employees/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/employees/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/employees/` | Create | JWT, HR/Admin |
| GET | `/api/v1/employees/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/employees/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/employees/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches employee_code, user__first_name, user__last_name, designation), `?ordering=<field>`, filter on department, employment_status.

### Departments — `/api/v1/departments/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/departments/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/departments/` | Create | JWT, HR/Admin |
| GET | `/api/v1/departments/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/departments/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/departments/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches name, code), `?ordering=<field>`, filter on n/a.

### Attendance — `/api/v1/attendance/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/attendance/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/attendance/` | Create | JWT, HR/Admin |
| GET | `/api/v1/attendance/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/attendance/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/attendance/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches employee__employee_code), `?ordering=<field>`, filter on status, employee, date.

### Leave — `/api/v1/leave/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/leave/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/leave/` | Create | JWT, HR/Admin |
| GET | `/api/v1/leave/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/leave/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/leave/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches employee__employee_code, leave_type), `?ordering=<field>`, filter on status, leave_type, employee.

### Payroll — `/api/v1/payroll/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/payroll/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/payroll/` | Create | JWT, HR/Admin |
| GET | `/api/v1/payroll/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/payroll/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/payroll/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches employee__employee_code), `?ordering=<field>`, filter on month, year, employee.

### Recruitment — `/api/v1/recruitment/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/recruitment/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/recruitment/` | Create | JWT, HR/Admin |
| GET | `/api/v1/recruitment/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/recruitment/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/recruitment/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches candidate_name, candidate_email, job_title), `?ordering=<field>`, filter on status, department.

### Documents — `/api/v1/documents/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/documents/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/documents/` | Create | JWT, HR/Admin |
| GET | `/api/v1/documents/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/documents/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/documents/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches employee__employee_code, document_type), `?ordering=<field>`, filter on document_type, employee.

### Performance — `/api/v1/performance/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/performance/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/performance/` | Create | JWT, HR/Admin |
| GET | `/api/v1/performance/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/performance/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/performance/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches employee__employee_code, review_period), `?ordering=<field>`, filter on rating, employee.

### Assets — `/api/v1/assets/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/assets/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/assets/` | Create | JWT, HR/Admin |
| GET | `/api/v1/assets/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/assets/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/assets/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches asset_code, name, category), `?ordering=<field>`, filter on status, category, assigned_to.

### Projects — `/api/v1/projects/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/projects/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/projects/` | Create | JWT, HR/Admin |
| GET | `/api/v1/projects/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/projects/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/projects/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches name), `?ordering=<field>`, filter on status, department, manager.

### Notifications — `/api/v1/notifications/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/notifications/` | List (paginated, filter/search/order) | JWT, any authenticated |
| POST | `/api/v1/notifications/` | Create | JWT, HR/Admin |
| GET | `/api/v1/notifications/{id}/` | Retrieve | JWT, any authenticated |
| PUT/PATCH | `/api/v1/notifications/{id}/` | Update | JWT, HR/Admin |
| DELETE | `/api/v1/notifications/{id}/` | Delete | JWT, HR/Admin |

Query params: `?search=<text>` (searches title), `?ordering=<field>`, filter on is_read, recipient.

### Dashboard — `/api/v1/dashboard/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/dashboard/summary/` | Aggregated headcount, attendance, leave, payroll, recruitment, asset, project stats | JWT, HR/Admin |

### Reports — `/api/v1/reports/`

| Method | Endpoint | Description | Auth |
|--------|----------|--------------|------|
| GET | `/api/v1/reports/employees/<csv\|excel\|pdf>/` | Export employee list | JWT, HR/Admin |
| GET | `/api/v1/reports/attendance/<csv\|excel\|pdf>/` | Export attendance log | JWT, HR/Admin |
| GET | `/api/v1/reports/payroll/<csv\|excel\|pdf>/` | Export payroll records | JWT, HR/Admin |

## Error Codes

| Code | Meaning |
|------|---------|
| 400 | Validation error |
| 401 | Missing/invalid JWT |
| 403 | Authenticated but insufficient role |
| 404 | Not found |
| 500 | Unhandled server error |
