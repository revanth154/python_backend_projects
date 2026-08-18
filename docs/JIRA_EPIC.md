# Epic: Dashboard & Analytics Module

**Sprint:** HRMS Backend Sprint 9
**Priority:** Critical
**Estimated Time:** 8 Hours

## Objective

Create a centralized analytics dashboard for HR, Managers, Payroll, and Admin users.

## Stories

| Story | Description | Status |
|---|---|---|
| DASH-1 | Employee Dashboard API (Total / Active / New Joiners / Resigned) | Done |
| DASH-2 | Attendance Dashboard API (Present / Absent / Leave / WFH) | Done |
| DASH-3 | Payroll Dashboard API (Payroll Cost / Pending Payroll / Salary Distribution) | Done |
| DASH-4 | Recruitment Dashboard API (Open Positions / Candidates / Interviews / Offers) | Done |
| DASH-5 | Leave Dashboard API (Pending Requests / Approved Leaves / Leave Balance) | Done |
| DASH-6 | Performance Dashboard API (Review Progress / Top Performers / Average Rating) | Done |
| DASH-7 | Asset Dashboard API (Available / Assigned / Maintenance) | Done |
| AUDIT-1 | AuditLog model + write path (CRUD, Approval, Password Change, Role Change) | Done |
| AUDIT-2 | SystemActivity model + API | Done |
| AUDIT-3 | LoginHistory model + API (Login / Logout tracking) | Done |
| RPT-1 | Company Dashboard report generation | Done |
| RPT-2 | Department Dashboard report generation | Done |
| RPT-3 | Executive Report generation | Done |
| RPT-4 | PDF export for all reports | Done |
| RPT-5 | Excel export for all reports | Done |
| TEST-1 | Dashboard API test suite | Done |
| TEST-2 | Audit API test suite | Done |
| TEST-3 | Analytics/Report API test suite | Done |

## Acceptance Criteria

- [x] Dashboard APIs — 7 dashboards implemented (Employee, Attendance, Payroll, Recruitment, Leave, Performance, Asset)
- [x] Analytics APIs — aggregation-based metrics backing every dashboard and report endpoint
- [x] Audit Logs — AuditLog, SystemActivity and LoginHistory models and read APIs, with a `recordAudit()` write path wired for CRUD, approval actions, password changes and role changes
- [x] Executive Reports — Company, Department and Executive report endpoints with JSON/PDF/Excel export
- [x] Testing Complete — Jest + Supertest suites for Dashboard, Audit and Report APIs, configured for a 90% coverage threshold on lines/statements/functions

## Out of Scope / Follow-up

- Authentication/registration flows (assumed to exist in a separate Auth module; this module only consumes the resulting JWT).
- Frontend dashboard UI — this epic delivers backend APIs only.
- Real-time/streaming updates (e.g., WebSocket push for live dashboard refresh) — not requested in this sprint's ticket.
- Fine-grained per-field audit diffing beyond the generic `before`/`after` payload capture.
