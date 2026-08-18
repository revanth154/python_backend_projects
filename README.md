# HRMS Dashboard, Analytics & Audit System

**Sprint:** HRMS Backend Sprint 9
**Module:** Dashboard & Analytics
**Priority:** Critical
**Estimated Time:** 8 Hours
**Jira Epic:** Dashboard & Analytics Module

## Objective

A centralized analytics dashboard backend for **HR, Managers, Payroll, and Admin** users, covering Employee, Attendance, Payroll, Recruitment, Leave, Performance and Asset dashboards, plus a full Audit module (AuditLog / SystemActivity / LoginHistory) and exportable Company / Department / Executive reports.

## Tech Stack

- **Runtime:** Node.js + Express
- **Database:** MongoDB (Mongoose ODM)
- **Auth:** JWT bearer tokens with role-based access control (RBAC)
- **Exports:** PDFKit (PDF), ExcelJS (Excel)
- **Testing:** Jest + Supertest + mongodb-memory-server

## Getting Started

```bash
npm install
cp .env.example .env   # update MONGO_URI / JWT_SECRET as needed
npm run dev             # starts on http://localhost:5000
```

## Running Tests

```bash
npm test
```

Tests spin up an in-memory MongoDB instance (no external DB required) and run against the real Express app via Supertest. Coverage threshold is configured at 90% lines/statements, 90% functions, 80% branches (see `package.json > jest.coverageThreshold`), matching the sprint's testing coverage target.

## Project Structure

```
src/
  config/db.js                 MongoDB connection
  models/                      Mongoose schemas (see below)
  middleware/
    auth.js                    JWT authentication + RBAC authorize()
    auditLogger.js             recordAudit() + autoAuditCRUD() helpers
  controllers/
    dashboard/                 7 dashboard controllers
    audit/                     AuditLog / SystemActivity / LoginHistory controllers
    reports/                   Company / Department / Executive report controller
  routes/                      Express routers, mounted under /api/v1
  utils/
    exportPDF.js                PDF streaming helper
    exportExcel.js               Excel streaming helper
    responseHandler.js           success()/failure() response envelope
  app.js                        Express app (middleware, routes, error handler)
  server.js                     Entry point
tests/
  setup.js                      In-memory Mongo + JWT test helpers
  dashboard.test.js
  audit.test.js
  reports.test.js
docs/
  API_DOCUMENTATION.md          Full endpoint reference
  JIRA_EPIC.md                  Epic, stories and acceptance criteria
```

## Models

| Model | Purpose |
|---|---|
| `Employee` | Core employee record referenced by every other module |
| `Attendance` | Daily attendance status per employee |
| `Payroll` | Per-employee, per-pay-period payroll record |
| `Recruitment` (`Position`, `Candidate`, `Interview`, `Offer`) | Recruitment pipeline |
| `Leave` (`LeaveRequest`, `LeaveBalance`) | Leave requests and entitlement balances |
| `Performance` (`PerformanceReview`) | Review cycle status and ratings |
| `Asset` | Company asset inventory and assignment |
| `AuditLog` | CRUD, approval, password-change, role-change actions |
| `SystemActivity` | System/background job events |
| `LoginHistory` | Login / logout / failed-login events |

## Role-Based Access Summary

| Area | HR | Manager | Payroll | Admin |
|---|---|---|---|---|
| Employee / Attendance / Leave / Performance dashboards | Yes | Yes | No | Yes |
| Payroll dashboard | Yes | No | Yes | Yes |
| Recruitment / Asset dashboards | Yes | No | No | Yes |
| Audit logs / login history / system activity | Yes | No | No | Yes |
| Company / Department reports | Yes | Department only | No | Yes |
| Executive report | No | No | No | Yes |

See `docs/API_DOCUMENTATION.md` for full endpoint-by-endpoint detail and `docs/JIRA_EPIC.md` for the epic/story breakdown and acceptance criteria.

## Notes / Assumptions

- Authentication (login/registration) is assumed to exist elsewhere in the HRMS backend; this module consumes the resulting JWT and role claim. `recordLoginEvent()` in `loginHistory.controller.js` is exposed for the auth module to call on login/logout/failed-login.
- Report exports (`?format=pdf|excel`) stream directly to the response rather than writing temp files, to avoid disk cleanup concerns under load.
- All dashboard/report aggregations use MongoDB aggregation pipelines so metrics stay accurate as data volume grows, rather than being computed in application code.
