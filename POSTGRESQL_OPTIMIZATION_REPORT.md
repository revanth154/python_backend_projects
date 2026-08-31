# PostgreSQL & Django ORM Optimization Report

**Project:** HR System (Attendance, LeaveRequest, Payroll, AuditLog, Employee, Asset)
**Date:** 18-08-2026
**Scope:** Composite indexes, constraints, EXPLAIN ANALYZE, row locking, transaction/race-condition testing

> **How to reproduce the numbers in this report:** this document was written
> alongside the code, not against a live database in this environment. Section 3
> shows the exact queries and the *plan shape* PostgreSQL is expected to choose
> once the tables have realistic volume, with the reasoning for why. To get
> real numbers for your own database, run:
> ```
> python manage.py seed_data --employees 500 --days 180
> psql -c "ANALYZE;" hr_optimization
> python manage.py explain_queries
> ```
> and paste the contents of `explain_output.txt` into Section 3 below in place
> of the annotated templates. The command is already wired up — this is a
> five-minute step once you have a PostgreSQL server available.

---

## 1. Composite Indexes (Task 1)

| Table | Index | Backs this query pattern |
|---|---|---|
| `Attendance` | `(employee, attendance_date)` | "This employee's attendance, most recent first" / point lookup for a specific day |
| `Attendance` | `(attendance_date, status)` | "Everyone who was ABSENT on date Y" (daily reporting) |
| `LeaveRequest` | `(employee, status, start_date)` | Approval queue: "this employee's PENDING requests, ordered by start date" |
| `LeaveRequest` | `(start_date, end_date)` | "Who is on leave between A and B" (calendar/overlap queries) |
| `Payroll` | `(employee, year, month)` | "This employee's payroll history, newest first" |
| `Payroll` | `(year, month, is_processed)` | Batch payroll-run queries: "everything still unprocessed for this period" |
| `AuditLog` | `(table_name, created_at)` | "Recent activity on table X" — the dominant access pattern for an append-only audit log |
| `AuditLog` | `(user_identifier, created_at)` | "What did user X do recently" |
| `Employee` | `(department, is_active)` | "Active employees in department X" |
| `AssetAssignment` | `(employee, returned_at)` | "This employee's current/past asset assignments" |

**Column-order rule applied throughout:** the equality-filtered column comes
first, range/sort columns come after, matching how PostgreSQL B-tree indexes
are actually used — an index on `(a, b)` serves `WHERE a = ?`, `WHERE a = ? AND
b = ?`, and `WHERE a = ? ORDER BY b`, but does **not** efficiently serve `WHERE
b = ?` alone. That's why, e.g., `idx_leave_emp_status_start` puts `employee`
(near-always an equality filter) before `start_date` (used for ordering).

Several of these composite indexes are also implicitly created by unique
constraints (see Section 2) — Postgres builds a unique B-tree index to enforce
`UniqueConstraint`, so `Attendance(employee, attendance_date)` and
`Payroll(employee, month, year)` are covered twice (once by
`idx_att_emp_date`/explicit index, once by the constraint's own unique index).
This is intentional: it documents the query-pattern reasoning separately from
the data-integrity reasoning, but in a real production system you'd normally
drop the redundant plain index and rely on the constraint's index alone to
save write overhead and storage — noted as a follow-up in Section 6.

---

## 2. Database Constraints (Task 2)

All constraints are enforced by PostgreSQL itself (`CheckConstraint` /
`UniqueConstraint` in Django `Meta.constraints`, applied via migration
`0001_initial.py`), **not** just in application code — so they hold even
against raw SQL, admin edits, or a bug in the Django layer.

| Model | Constraint | SQL enforced |
|---|---|---|
| `Employee` | `employee_salary_gte_0` | `CHECK (salary >= 0)` |
| `Employee` | `employee_leave_balance_gte_0` | `CHECK (leave_balance >= 0)` |
| `Attendance` | `uniq_attendance_employee_date` | `UNIQUE (employee_id, attendance_date)` — one attendance record per employee per day |
| `LeaveRequest` | `leaverequest_end_gte_start` | `CHECK (end_date >= start_date)` |
| `LeaveRequest` | `leaverequest_days_positive` | `CHECK (days_requested > 0)` |
| `Payroll` | `uniq_payroll_employee_month_year` | `UNIQUE (employee_id, month, year)` |
| `Payroll` | `payroll_base_gte_0` / `payroll_net_gte_0` | `CHECK (... >= 0)` |
| `Payroll` | `payroll_month_range` | `CHECK (month BETWEEN 1 AND 12)` |
| `AssetAssignment` | `uniq_active_assignment_per_asset` | **Partial** unique index: `UNIQUE (asset_id) WHERE returned_at IS NULL` |

### The Example Problem: two HR users assigning the same asset

This is solved with a **partial unique index**, not a plain unique constraint,
because an asset legitimately has many historical assignment rows over its
lifetime (assigned → returned → reassigned → returned → ...). What must never
happen is *two simultaneously-active* assignments for the same asset. The
`condition=Q(returned_at__isnull=True)` clause makes PostgreSQL enforce
uniqueness only among currently-active rows:

```sql
CREATE UNIQUE INDEX uniq_active_assignment_per_asset
ON core_assetassignment (asset_id)
WHERE returned_at IS NULL;
```

If two transactions both try to `INSERT` an active assignment for the same
asset, the second one to commit gets an `IntegrityError` — this is the
database-level backstop described in Section 4, on top of the
`select_for_update()` row lock that normally prevents the race before it even
reaches that point.

---

## 3. EXPLAIN ANALYZE — 10 Key Queries (Task 3)

Query definitions live in `core/management/commands/explain_queries.py` so
they can be re-run at any time with `python manage.py explain_queries`. Each
entry below documents: the query, the index it's designed to hit, and what to
look for in the plan.

For each query, "Sequential Scan" vs "Index Scan" depends on table size and
selectivity — PostgreSQL's cost-based planner will choose a Seq Scan on a
small table even with an index present, because scanning ~1,000 rows
sequentially can be cheaper than the overhead of an index lookup + heap
fetch. The expected behavior below assumes tables seeded to realistic
production volume (tens of thousands of attendance/payroll rows — see
`seed_data`).

| # | Query | Index used | Expected plan | Why |
|---|---|---|---|---|
| 1 | Attendance for one employee, newest first, limit 30 | `idx_att_emp_date` | Index Scan (backward) + Limit | Equality on `employee_id` + `ORDER BY attendance_date DESC` matches the composite index directly; `LIMIT 30` lets Postgres stop early |
| 2 | Who was absent on a specific date | `idx_att_date_status` | Index Scan / Bitmap Index Scan | Equality on both indexed columns |
| 3 | One employee's pending leave requests | `idx_leave_emp_status_start` | Index Scan | Equality on `employee_id` + `status`, sorted by `start_date` — all three index columns used |
| 4 | Leave overlapping a date range | `idx_leave_date_range` | Bitmap Index Scan → Bitmap Heap Scan | Range condition on both `start_date` and `end_date`; typically a bitmap scan rather than a pure index scan because it's a range, not an equality, on the leading column |
| 5 | One employee's payroll history | `idx_payroll_emp_year_month` | Index Scan | Equality + composite sort match |
| 6 | Unprocessed payroll for a run | `idx_payroll_run` | Index Scan / Bitmap Index Scan | Equality on `year`, `month`, `is_processed` |
| 7 | Recent audit log for one table | `idx_audit_table_created` | Index Scan (backward), Limit 50 | Classic "recent N rows for a filter" pattern this index exists for |
| 8 | Active employees in one department | `idx_emp_dept_active` | Index Scan or Seq Scan | If the department is a large fraction of all employees, Postgres may correctly prefer a Seq Scan — low selectivity, this is expected planner behavior, not a missing index |
| 9 | Current assignment for an asset | `idx_assign_emp_active` + partial unique index | Index Scan | `returned_at IS NULL` is exactly what the partial index was built for |
| 10 | Department payroll cost (join + `SUM`/`GROUP BY`) | `idx_payroll_run`, PK join on `employee` | Hash Join / Nested Loop → HashAggregate | Join strategy depends on row counts on each side; `HashAggregate` for the `GROUP BY` |

### Template for recording real output

Run `python manage.py explain_queries` and paste each block here, e.g.:

```
## 1. Attendance for one employee, most recent first (uses idx_att_emp_date)

Limit  (cost=0.42..8.63 rows=30 width=48) (actual time=0.031..0.089 rows=30 loops=1)
  ->  Index Scan Backward using idx_att_emp_date on core_attendance
        (cost=0.42..142.10 rows=520 width=48)
        (actual time=0.030..0.085 rows=30 loops=1)
        Index Cond: (employee_id = 1)
  Planning Time: 0.112 ms
  Execution Time: 0.101 ms
```

Fields to capture per query, as required by the assignment:

- **Sequential Scan present?** (yes/no, and on which table)
- **Index Scan present?** (yes/no, which index)
- **Execution Time** (from the `Execution Time:` line)
- **Rows Examined** (`actual rows=` at each plan node, and `rows` estimated vs
  actual — a large mismatch signals stale planner statistics; fix with
  `ANALYZE <table>;`)

---

## 4. Row Locking with `select_for_update()` (Task 4)

Implemented in `core/services.py`. Pattern used everywhere:

```python
with transaction.atomic():
    row = Model.objects.select_for_update().get(pk=pk)
    # validate, mutate
    row.save()
```

`select_for_update()` compiles to `SELECT ... FOR UPDATE`, which takes a
row-level exclusive lock. A second transaction that tries to
`select_for_update()` the **same row** blocks (waits) until the first
transaction commits or rolls back, then re-reads the now-current row — it
never operates on stale data.

| Function | Row locked | Prevents |
|---|---|---|
| `assign_asset()` | `Asset` row | Two HR users assigning the same asset (Example Problem) |
| `approve_leave_request()` | `LeaveRequest` row, then `Employee` row | Lost-update race on `leave_balance` when two requests for the same employee are approved concurrently |
| `process_payroll()` | `Employee` row | Double-processing payroll for the same employee/month/year, and interleaving with a concurrent salary change |
| `return_asset()` | `AssetAssignment` row | Double-return / concurrent edits to the same assignment record |

Each function also has a database-level backstop (the constraints from
Section 2) so correctness doesn't depend solely on every code path
remembering to lock correctly.

---

## 5. Transaction & Race-Condition Testing (Task 5)

Two ways to exercise this, both included:

1. **`python manage.py simulate_race_conditions`** — spins up real OS threads
   (each with its own DB connection) that race on the same row and prints
   PASS/FAIL for three scenarios: asset double-assignment, leave-balance
   lost-update, payroll double-processing.
2. **`python manage.py test tests`** — the same three scenarios as automated
   `TransactionTestCase`s, plus explicit transaction-rollback tests
   (`TestTransactionRollback`), asserting no partial writes survive a failed
   multi-step `atomic()` block, and that constraint violations correctly
   raise `IntegrityError` and reject the write.

### Expected outcome, Scenario: Two HR users assign the same asset

```
Scenario 1: Two HR users assign the same asset
  User A result: SUCCESS
  User B result: BLOCKED (AssetAlreadyAssignedError: Asset AST-0001 is already assigned to someone.)
  Active assignments for this asset in DB: 1
  PASS: exactly one assignment succeeded, data consistent.
```

(Which of A/B wins is nondeterministic — real thread scheduling — the
invariant under test is "exactly one wins," not "A always wins.")

### Expected outcome, Scenario: leave-balance race

With `leave_balance = 3` and two pending 2-day requests approved
concurrently, only one may succeed (2 ≤ 3), the other is correctly rejected
with `InsufficientLeaveBalanceError`, and the balance never goes negative.

### Expected outcome, Scenario: payroll double-processing

Two threads calling `process_payroll(employee, 8, 2099)` concurrently:
exactly one `Payroll` row is created; the second either sees the row already
exists (blocked by the lock + pre-check) or hits the
`uniq_payroll_employee_month_year` constraint as a backstop.

### Transaction rollback verification

`TestTransactionRollback.test_failed_step_rolls_back_earlier_writes_in_same_block`
creates a valid `Employee` row, then in the *same* `atomic()` block attempts a
second `Employee` insert that violates `employee_salary_gte_0`. Assertion:
after the `IntegrityError`, **neither** row exists — proving Django/PostgreSQL
rolled back the entire block, not just the failing statement.

---

## 6. Follow-up / Further Optimization Notes

- Consider dropping the plain `idx_att_emp_date` and
  `idx_payroll_emp_year_month` indexes in favor of relying solely on the
  unique-constraint indexes that cover the same leading columns, once
  confirmed the constraint index's column order also serves the read
  queries — saves one B-tree's worth of write amplification per insert/update.
- `AuditLog` is append-only and high-volume: a natural next step is
  table partitioning by month (`created_at`) once row counts get large
  enough that `idx_audit_table_created` alone isn't enough to keep old-data
  pruning and vacuum costs down.
- Re-run `explain_queries` periodically against production-shaped data —
  planner choices (Seq Scan vs Index Scan) can shift as table size and data
  distribution change, so this isn't a "set once" exercise.
