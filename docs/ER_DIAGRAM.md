# ER Diagram

```mermaid
erDiagram
    USER ||--o| EMPLOYEE : has
    DEPARTMENT ||--o{ EMPLOYEE : employs
    EMPLOYEE ||--o{ EMPLOYEE : manages
    EMPLOYEE ||--o{ ATTENDANCE : logs
    EMPLOYEE ||--o{ LEAVEREQUEST : requests
    EMPLOYEE ||--o{ PAYSLIP : receives
    DEPARTMENT ||--o{ JOBAPPLICATION : posts
    EMPLOYEE ||--o{ EMPLOYEEDOCUMENT : owns
    EMPLOYEE ||--o{ PERFORMANCEREVIEW : reviewed_in
    EMPLOYEE ||--o{ ASSET : assigned
    DEPARTMENT ||--o{ PROJECT : owns
    EMPLOYEE }o--o{ PROJECT : member_of
    USER ||--o{ NOTIFICATION : receives
```

## Key Relationships

- **User → Employee**: one-to-one. Every employee record is backed by an auth `User`.
- **Department → Employee**: one-to-many. A department has many employees; an employee belongs to one department.
- **Employee → Employee** (self FK `manager`): supports the reporting hierarchy.
- **Employee → Attendance / LeaveRequest / Payslip / Documents / PerformanceReview**: one-to-many, each scoped to the owning employee.
- **Department → JobApplication / Project**: one-to-many.
- **Employee ↔ Project**: many-to-many via `members`.
- **User → Notification**: one-to-many.

Full column-level detail is in [`DATABASE_SCHEMA.sql`](DATABASE_SCHEMA.sql).
