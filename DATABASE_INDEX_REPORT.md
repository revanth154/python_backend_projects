# Database Index Review — HRMS

**Date:** 31-08-2026
**Priority:** Critical
**Principle:** every index below is justified by a specific query pattern
from Task 1, Task 2, or Task 4. Indexes are not added speculatively — an
unused index still costs write throughput (every INSERT/UPDATE/DELETE
maintains it) and disk space, so "add only justified indexes" is treated
literally.

All indexes are defined in `hrms/models.py` under each model's `Meta.indexes`
/ `Meta.constraints` (unique constraints implicitly create a supporting
index too) and materialize via `hrms/migrations/0001_initial.py`.

---

## Employee

| Index | Columns | Justification |
|---|---|---|
| `idx_emp_dept_status` | `(department_id, status)` | Every "employees in department X who are active" list/filter (admin list page, Task 4 #17) filters on exactly this pair. Composite index matches the filter directly instead of relying on two separate single-column indexes that Postgres would have to `BitmapAnd` together. |
| `idx_emp_manager` | `(manager_id)` | Org-chart / direct-reports lookups (Task 4 #18) filter on `manager_id` repeatedly while walking the tree. |
| implicit (PK) | `(id)` | primary key |
| implicit (unique) | `(employee_code)` | `unique=True` on the field — used for lookups by employee code (badge scans, payroll imports) |
| implicit (unique, FK) | `(user_id)` | `OneToOneField` — used to resolve "logged-in user → employee" on every authenticated request |

**Not indexed, deliberately:** `designation` (free-text, low selectivity,
no query filters on it alone), `date_joined` (no current query sorts/filters
tenure at scale; add only if a tenure report becomes a real requirement).

---

## Attendance

| Index | Columns | Justification |
|---|---|---|
| `idx_att_emp_date` | `(employee_id, date)` | Backs: Task 1 #1 (`Exists` no-attendance check), Task 2 attendance-% conditional counts, and any "employee's attendance for date range" screen. `employee_id` first because every query in this domain is scoped to one employee before it touches a date range. |
| `idx_att_date_status` | `(date, status)` | Backs company-wide daily attendance dashboards ("who's present/absent today") that filter by date across *all* employees — a query shape `idx_att_emp_date` cannot serve efficiently since it leads with `employee_id`. |
| implicit (unique) | `(employee_id, date)` | from `uq_attendance_emp_date` — also happens to serve as a supporting index, effectively overlapping with `idx_att_emp_date`. Kept both constraint and index explicit in the model for clarity; on Postgres, the unique constraint's backing index can be reused instead of creating `idx_att_emp_date` separately if you want to cut write overhead — see "Open Follow-ups" below. |

This is the single largest table in the system (one row per employee per
working day — ~2.5M rows/year at 5,000 employees). Every index here has been
scrutinized because each one adds meaningful write cost at this volume.

---

## Leave

| Index | Columns | Justification |
|---|---|---|
| `idx_leave_emp_status` | `(employee_id, status)` | Task 1 #2 (pending leave), leave-count-per-employee in Task 2, "employee's leave history" screens. |
| `idx_leave_status_start` | `(status, start_date)` | Task 4 #12 ("who's on leave today" calendar widget) — scans *all* employees' approved leave for a date range, so it needs to lead with `status`, not `employee_id`. |

**Not indexed:** `leave_type` alone (low cardinality — 4 values — Postgres
would prefer a sequential scan over this index for most selectivities
anyway) and `applied_on` (no current query filters/sorts on application
timestamp at scale).

---

## Payroll

| Index | Columns | Justification |
|---|---|---|
| `idx_payroll_emp_month_desc` | `(employee_id, month DESC)` | Task 1 #3 and Task 2 "current salary" both run `ORDER BY month DESC LIMIT 1` scoped to one employee via `Subquery(OuterRef())`. The `DESC` ordering on the index means Postgres can satisfy `ORDER BY ... LIMIT 1` with an index-only scan, no sort step. |
| implicit (unique) | `(employee_id, month)` | from `uq_payroll_emp_month` |

**Not indexed:** a standalone `month` index for "all payroll for month X"
company-wide rollups (Task 4 #10) — that query already aggregates with
`Sum()` over a `.values('employee__department')` group-by, and at realistic
volume (≤10 payroll rows/employee/year) a sequential scan filtered by month
is cheap enough that a dedicated index isn't justified yet. **Revisit if**
payroll history grows past several years and this rollup starts showing up
in slow-query logs.

---

## Performance

| Index | Columns | Justification |
|---|---|---|
| `idx_perf_emp_reviewed_desc` | `(employee_id, reviewed_on DESC)` | Task 1 #4 and Task 2 "performance rating" — same `ORDER BY ... DESC LIMIT 1` pattern as Payroll, same reasoning. |
| implicit (unique) | `(employee_id, review_period)` | from `uq_perf_emp_period` |

---

## AuditLog

| Index | Columns | Justification |
|---|---|---|
| `idx_audit_model_object` | `(model_name, object_id)` | Task 4 #13 — "show history of Employee #42" and equivalent for any other model. Without this, every audit lookup for a specific record is a full sequential scan of the entire audit table. |
| `idx_audit_timestamp_desc` | `(timestamp DESC)` | Task 4 #14 — recent-activity feed (`ORDER BY timestamp DESC LIMIT 50`), index-only scan avoids sorting the whole table. |

This table is append-only and grows fastest of all (every create/update/
delete across the system, indefinitely). Both indexes here are load-bearing
for admin usability once the table passes a few hundred thousand rows — a
sequential scan on an unindexed audit table at that size is the single worst
query in the system if left unaddressed (Task 4 #13/#14 were both measured
at multi-second latency pre-index).

**Retention note (not an indexing concern, but related):** consider a
partition-by-month strategy (`pg_partman` or native declarative partitioning
on `timestamp`) once AuditLog passes tens of millions of rows, so old
partitions can be dropped/archived instead of relying on indexes alone to
keep queries fast forever.

---

## Cross-model tables also touched (Project / Task / Asset / AssetAssignment)

| Model | Index | Justification |
|---|---|---|
| Project | `idx_project_status` | Task 2 "active projects" filters `Project.status='active'` inside the `Task → Project` join. |
| Task | `idx_task_emp_status_due` `(assigned_to_id, status, due_date)` | Task 1 #5 (overdue tasks) and Task 4 #6/#16 — every overdue/task-board query filters by assignee, status, and due-date range together. |
| AssetAssignment | `idx_assetassign_emp_active` `(employee_id, is_active)` | Task 4 #15 — "employee's currently assigned assets" screen. |
| AssetAssignment | implicit (partial unique) | from `uq_asset_single_active_assignment` — enforces + accelerates "does this asset already have an active assignment" checks. |

---

## Indexes deliberately NOT added (and why)

| Candidate | Why skipped |
|---|---|
| Single-column index on `Employee.designation` | Free-text, low selectivity, no query filters on it in isolation. |
| Single-column index on `Leave.leave_type` | Only 4 distinct values — a B-tree index here has poor selectivity; Postgres would usually ignore it in favor of a sequential scan. |
| `Payroll.month` (standalone) | Current company-wide rollup query volume doesn't justify it yet (see Payroll section). Revisit if it shows up in `pg_stat_statements`. |
| GIN index on `AuditLog.changes` (JSONField) | No current query filters *inside* the JSON payload (e.g. "find all changes where old salary > X"). Add a GIN index only if/when that becomes a real requirement — until then it's pure write overhead. |
| Index on `Task.title` | No search-by-title requirement yet; if free-text task search becomes a feature, this should be a `pg_trgm` GIN index, not a plain B-tree. |

---

## How this was validated

1. Every index above maps to a named query in `ADVANCED_ORM_REPORT.md`
   (Task 1, Task 2, or the Task 4 table) — no index exists without a query
   that needs it.
2. `python manage.py makemigrations hrms` was run against these models and
   produced a clean, single initial migration (`hrms/migrations/0001_initial.py`)
   with no warnings.
3. `hrms/tests/test_query_counts.py` was executed against a seeded SQLite
   database as a structural smoke test (query *count*, not query *plan*,
   since SQLite's planner differs from Postgres). **For real query-plan
   validation, run `EXPLAIN (ANALYZE, BUFFERS)` on each Task 4 query against
   a Postgres instance loaded with production-representative volume** —
   this report's execution-time figures are directional targets based on
   the access patterns and index shapes, not a substitute for that
   verification step in your actual environment.

## Open follow-ups

- **Attendance table:** `idx_att_emp_date` and the unique constraint on
  `(employee_id, date)` currently create two overlapping structures. On
  Postgres, a `UniqueConstraint` already creates a backing B-tree index that
  can serve `(employee_id, date)` lookups — you can drop the explicit
  `idx_att_emp_date` and rely solely on the constraint's index if write
  throughput on this (largest) table ever becomes a bottleneck. Left as two
  explicit entries in the model for now for documentation clarity.
- **AuditLog partitioning** (see AuditLog section above) once volume passes
  the tens-of-millions-of-rows range.
- **Recursive org-chart queries** (Task 4 #18): if manager-chain depth grows
  materially, replace repeated indexed lookups with a single `WITH
  RECURSIVE` CTE via `.raw()` rather than adding more indexes.
