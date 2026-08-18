# API Documentation

Base URL: `/api/v1`
Auth: `Authorization: Bearer <JWT>` on every route below (all are protected).
Response envelope: `{ success: boolean, data?: any, error?: { code, message }, meta?: {...} }`

---

## 1. Employee Dashboard

`GET /dashboard/employee`
Roles: HR, MANAGER, ADMIN
Query: `from`, `to` (ISO dates, optional — defaults to current month)

```json
{
  "success": true,
  "data": {
    "totalEmployees": 245,
    "activeEmployees": 231,
    "newJoiners": 6,
    "resignedEmployees": 2,
    "byDepartment": [{ "department": "Engineering", "count": 80 }],
    "period": { "from": "2026-08-01T00:00:00.000Z", "to": "2026-08-31T23:59:59.000Z" }
  }
}
```

## 2. Attendance Dashboard

`GET /dashboard/attendance`
Roles: HR, MANAGER, ADMIN
Query: `from`, `to`, `department` (optional)

```json
{
  "success": true,
  "data": {
    "present": 210, "absent": 8, "leave": 12, "wfh": 15, "halfDay": 0,
    "total": 245, "attendanceRate": 91.84,
    "period": { "from": "...", "to": "..." }
  }
}
```

## 3. Payroll Dashboard

`GET /dashboard/payroll`
Roles: HR, PAYROLL, ADMIN
Query: `payPeriod` (e.g. `2026-08`, optional — defaults to current month)

```json
{
  "success": true,
  "data": {
    "payPeriod": "2026-08",
    "payrollCost": { "gross": 5200000, "net": 4600000, "deductions": 600000 },
    "pendingPayroll": 3,
    "salaryDistribution": [{ "department": "Engineering", "totalNet": 1800000, "headcount": 80 }]
  }
}
```

## 4. Recruitment Dashboard

`GET /dashboard/recruitment`
Roles: HR, ADMIN
Query: `department` (optional)

```json
{
  "success": true,
  "data": {
    "openPositions": 12,
    "candidates": { "total": 88, "byStage": { "APPLIED": 40, "INTERVIEW": 20, "OFFER": 5 } },
    "interviews": { "scheduled": 14, "completed": 30, "cancelled": 2, "noShow": 1 },
    "offers": { "drafted": 2, "sent": 5, "accepted": 3, "declined": 1, "withdrawn": 0 }
  }
}
```

## 5. Leave Dashboard

`GET /dashboard/leave`
Roles: HR, MANAGER, ADMIN
Query: `department`, `year` (optional)

```json
{
  "success": true,
  "data": {
    "pendingRequests": 9,
    "approvedLeaves": 54,
    "leaveBalance": { "casualRemaining": 1200, "sickRemaining": 900, "earnedRemaining": 1500, "employeesTracked": 245 },
    "year": 2026
  }
}
```

## 6. Performance Dashboard

`GET /dashboard/performance`
Roles: HR, MANAGER, ADMIN
Query: `cycle` (e.g. `2026-H1`, optional — defaults to latest cycle)

```json
{
  "success": true,
  "data": {
    "cycle": "2026-H1",
    "reviewProgress": { "total": 245, "completed": 180, "inProgress": 50, "notStarted": 15, "completionRate": 73.47 },
    "averageRating": 3.9,
    "topPerformers": [{ "employee": "Jane Doe", "department": "Engineering", "designation": "Senior Dev", "rating": 5 }]
  }
}
```

## 7. Asset Dashboard

`GET /dashboard/asset`
Roles: HR, ADMIN
Query: `category` (optional)

```json
{
  "success": true,
  "data": { "availableAssets": 40, "assignedAssets": 210, "maintenanceAssets": 5, "retiredAssets": 3, "total": 258 }
}
```

---

## Audit Module

### 8. Audit Logs

`GET /audit/logs`
Roles: HR, ADMIN
Query: `module`, `action`, `actor`, `from`, `to`, `page`, `limit`
Tracks: CRUD Operations, Approval Actions, Password Changes, Role Changes

`GET /audit/logs/:id` — single entry detail

### 9. System Activity

`GET /audit/system-activity`
Roles: HR, ADMIN
Query: `eventType`, `severity`, `from`, `to`, `page`, `limit`

### 10. Login History

`GET /audit/login-history`
Roles: HR, ADMIN
Query: `user`, `event` (`LOGIN`/`LOGOUT`/`LOGIN_FAILED`), `from`, `to`, `page`, `limit`
Tracks: Login, Logout

---

## Reports

All report endpoints accept `?format=json|pdf|excel` (default `json`).

`GET /reports/company` — Roles: HR, ADMIN
`GET /reports/department/:department` — Roles: HR, MANAGER (own department), ADMIN
`GET /reports/executive` — Roles: ADMIN only

Example (`format=json`):

```json
{
  "success": true,
  "data": {
    "title": "Company Dashboard Report",
    "scope": "COMPANY",
    "generatedAt": "2026-08-18T10:00:00.000Z",
    "headcount": { "total": 245, "active": 231, "newJoinersThisMonth": 6 },
    "recruitment": { "openPositions": 12 },
    "payroll": { "pendingPayroll": 3 },
    "leave": { "pendingRequests": 9 },
    "performance": { "averageRating": 3.9 },
    "assets": { "AVAILABLE": 40, "ASSIGNED": 210 },
    "attendanceThisMonth": { "PRESENT": 210, "ABSENT": 8 }
  }
}
```

`format=pdf` returns `Content-Type: application/pdf` as an attachment.
`format=excel` returns `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` as an attachment.

---

## Common Error Codes

| Code | HTTP Status | Meaning |
|---|---|---|
| `NO_TOKEN` | 401 | Missing Authorization header |
| `INVALID_TOKEN` | 401 | Expired or malformed JWT |
| `FORBIDDEN` | 403 | Role not permitted for this resource |
| `NOT_FOUND` | 404 | Resource/route does not exist |
| `SERVER_ERROR` | 500 | Unhandled exception |

## Health Check

`GET /health` — unauthenticated, returns service status for uptime monitoring.
