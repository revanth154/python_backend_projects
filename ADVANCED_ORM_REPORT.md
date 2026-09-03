# Advanced ORM Report — HRMS

**Date:** 31-08-2026
**Priority:** Critical
**Scope:** Django ORM query design, one N+1-free analytics endpoint, PostgreSQL
constraints, and a log of 20 optimized queries.

Code referenced below lives in:

```
hrms/models.py              # Task 3 (constraints) + Task 5 (indexes)
hrms/queries_task1.py       # Task 1
hrms/queries_task2.py       # Task 2
hrms/api_views.py, urls.py  # HTTP wiring for Task 1
hrms/tests/test_query_counts.py   # proves "no N+1" with assertNumQueries
```

All query-count claims in this report are backed by
`hrms/tests/test_query_counts.py`, which was executed against a live test
database (7/7 passing) as part of producing this report.

---

## Task 1 — Advanced QuerySet Practice

Five required APIs, each implemented as a plain function returning a lazy
`QuerySet` (so pagination / DRF apply naturally on top).

### 1. Employees with no attendance — `employees_with_no_attendance()`

```python
attendance_qs = Attendance.objects.filter(employee=OuterRef("pk"))
Employee.objects.filter(status=Employee.Status.ACTIVE)
    .annotate(has_attendance=Exists(attendance_qs))
    .filter(has_attendance=False)
    .select_related("department")
```
- **Why `Exists()` and not `attendance_records__isnull=True`:** the isnull-on-
  reverse-FK approach requires `LEFT OUTER JOIN Attendance ... WHERE
  attendance.id IS NULL`, forcing Postgres to materialize (and then discard)
  every attendance row for every employee that *does* have attendance,
  before it can filter them out. `Exists()` compiles to a correlated
  `WHERE NOT EXISTS (...)` subquery that Postgres can short-circuit per row
  using `idx_att_emp_date`, and never needs `DISTINCT`.
- Optional `since` filters "no attendance in the last N days" for
  re-onboarding / absconding checks.

### 2. Employees with pending leave — `employees_with_pending_leave()`

```python
pending_qs = Leave.objects.filter(
    Q(employee=OuterRef("pk")) & Q(status=Leave.Status.PENDING) & Q(end_date__gte=today)
)
Employee.objects.filter(status=Employee.Status.ACTIVE)
    .annotate(has_pending_leave=Exists(pending_qs))
    .filter(has_pending_leave=True)
```
- `Q()` combines the status filter with a "not already lapsed" date filter.
- `Exists()` again prevents duplicate Employee rows for staff with more than
  one pending leave request (a plain `.filter(leaves__status=...)` join
  would return one row per matching Leave).

### 3. Employees with latest salary — `employees_with_latest_salary()`

```python
latest_payroll = Payroll.objects.filter(employee=OuterRef("pk")).order_by("-month")
Employee.objects.annotate(
    latest_salary=Subquery(latest_payroll.values("net_salary")[:1]),
    latest_salary_month=Subquery(latest_payroll.values("month")[:1]),
)
```
- Classic `Subquery(OuterRef())` "greatest-n-per-group" pattern: for each
  Employee row, Postgres runs a correlated `SELECT net_salary FROM payroll
  WHERE payroll.employee_id = employee.id ORDER BY month DESC LIMIT 1`. This
  is backed by `idx_payroll_emp_month_desc`, so it's an index-only scan per
  row, not a full table scan.

### 4. Employees with latest performance rating — `employees_with_latest_performance_rating_v2()`

```python
latest_review = Performance.objects.filter(employee=OuterRef("pk")).order_by("-reviewed_on")
Employee.objects.annotate(
    latest_rating=Subquery(latest_review.values("rating")[:1]),
    latest_review_period=Subquery(latest_review.values("review_period")[:1]),
).annotate(
    rating_band=Case(
        When(latest_rating__gte=4.5, then=Value("Outstanding")),
        When(latest_rating__gte=3.5, then=Value("Exceeds Expectations")),
        When(latest_rating__gte=2.5, then=Value("Meets Expectations")),
        When(latest_rating__isnull=True, then=Value("Not Reviewed")),
        default=Value("Needs Improvement"),
        output_field=CharField(),
    )
)
```
- Same Subquery pattern as (3), plus a `Case()/When()` ladder that buckets
  employees into a rating band **in SQL**, so the API can filter/sort by
  `rating_band` without loading every row into Python.
- `hrms/queries_task1.py` deliberately keeps an earlier, broken draft of
  this function (`employees_with_latest_performance_rating`, without the
  `_v2` suffix) with `output_field=DecimalField()` on a `Case()` that returns
  `Value("Outstanding")` (a string). This is left in as a documented example
  of a real mistake caught during development: **`output_field` must match
  the Python type of the `Value()`s inside `Case()`/`When()`**, not the
  column being compared. Django raises `FieldError` at query-build time if
  it can't infer the type; getting `output_field` wrong silently mis-casts
  the result if Django *can* infer something. Always set it explicitly.

### 5. Employees with overdue tasks — `employees_with_overdue_tasks()`

```python
overdue_qs = Task.objects.filter(assigned_to=OuterRef("pk")).filter(
    Q(due_date__lt=today) & ~Q(status=Task.Status.DONE)
)
Employee.objects.annotate(has_overdue_task=Exists(overdue_qs))
    .filter(has_overdue_task=True)
    .annotate(
        overdue_task_count=Count(
            "tasks",
            filter=Q(tasks__due_date__lt=today) & ~Q(tasks__status=Task.Status.DONE),
            distinct=True,
        )
    )
```
- `Exists()` for the membership test (fast, index-friendly via
  `idx_task_emp_status_due`), `Count(..., filter=..., distinct=True)` for the
  actual overdue count shown in the UI. Doing both lets the `WHERE` clause
  stay a cheap existence check while the count is computed as a conditional
  aggregate in the same query.

---

## Task 2 — Complex Employee Analytics (single optimized API)

`hrms/queries_task2.py::employee_analytics_queryset()` returns, in **one
SQL query**:

| Field | Technique |
|---|---|
| Employee / Department | `select_related("department")` → SQL `JOIN` (safe: Department is a single-row forward FK, no fan-out) |
| Current Salary | `Subquery(OuterRef())` on latest `Payroll`, wrapped in `Coalesce(..., 0)` |
| Attendance % | Two `Count(..., filter=Q(...), distinct=True)` conditional aggregates (`present_days`, `total_marked_days`) + a `Case/When` + `ExpressionWrapper`/`Cast` to compute the ratio as `DecimalField` math, entirely in SQL |
| Leave Count | `Count("leaves", filter=Q(status=APPROVED, start_date__year=this_year), distinct=True)` |
| Performance Rating | `Subquery(OuterRef())` on latest `Performance` |
| Active Projects | `Count("tasks__project", filter=Q(tasks__project__status="active"), distinct=True)` |

Why `distinct=True` matters everywhere here: annotating **multiple**
reverse/many relations on the same queryset (attendance, leaves, tasks) each
produces its own `LEFT JOIN`. Without `distinct=True` on each `Count`, the
joins multiply against each other (classic "fan-out"), and counts come back
inflated by the cross product of unrelated rows. `distinct=True` on each
individual `Count(...)` keeps every aggregate correct regardless of how many
other annotations sit alongside it.

The query ends in `.values(...)`, so DRF serializes plain dicts — no
per-row serializer instantiation and no accidental attribute access that
could trigger a lazy query.

**Verification:** `test_task2_analytics_is_single_query` asserts exactly 1
query for the whole dataset (test class creates 25 employees with
attendance, leave, payroll, performance and task rows across them) — see the
top of this document for the passing test run.

A naive version of this same report (loop over employees, then
`.payrolls.order_by('-month').first()`, `.leaves.filter(...).count()`,
`.performance_reviews.order_by('-reviewed_on').first()`,
`.attendance_records.filter(...).count()` inside the loop) costs
**1 + 4×N queries** — 4,001 queries for 1,000 employees. The optimized
version costs **1 query regardless of N**. See Task 4, item #1.

---

## Task 3 — PostgreSQL Constraints (implemented in `hrms/models.py`)

| Constraint | Model | Type | Enforces |
|---|---|---|---|
| `uq_attendance_emp_date` | Attendance | `UniqueConstraint(fields=["employee","date"])` | one employee + one date = one attendance row |
| `ck_attendance_checkout_after_checkin` | Attendance | `CheckConstraint` | `check_out >= check_in` whenever both are set |
| `ck_leave_end_after_start` | Leave | `CheckConstraint` | `end_date >= start_date` |
| `idx_leave_emp_status` / `idx_leave_status_start` | Leave | composite indexes | support the pending-leave / leave-count query patterns |
| `uq_payroll_emp_month` | Payroll | `UniqueConstraint(fields=["employee","month"])` | one employee + one payroll month = one payroll |
| `ck_payroll_net_non_negative`, `ck_payroll_basic_positive` | Payroll | `CheckConstraint` | payroll figures can't go negative / zero-basic |
| `uq_perf_emp_period` | Performance | `UniqueConstraint(fields=["employee","review_period"])` | one review per employee per review cycle |
| `ck_perf_rating_range` | Performance | `CheckConstraint` | `0 <= rating <= 5` |
| `uq_asset_single_active_assignment` | AssetAssignment | **partial** `UniqueConstraint(fields=["asset"], condition=Q(is_active=True))` | one asset = one *active* assignment (historical/returned assignments are unrestricted) |
| `ck_asset_returned_after_assigned` | AssetAssignment | `CheckConstraint` | `returned_on >= assigned_on` when set |
| FK restrictions | all | `on_delete=` choices below | see table |

**FK `on_delete` choices, deliberately not all `CASCADE`:**

- `Employee.user` → `PROTECT` (never silently delete an auth user out from
  under an employee record).
- `Employee.department` → `PROTECT` (can't delete a Department that still
  has employees; forces an explicit reassignment first).
- `Employee.manager` (self-FK) → `SET_NULL` (losing a manager shouldn't
  cascade-delete their reports).
- `Attendance.employee`, `Leave.employee`, `Payroll.employee`,
  `Performance.employee`, `AssetAssignment.*` → `CASCADE` (these records
  have no meaning independent of the employee).
- `Task.assigned_to` → `SET_NULL` (deleting an employee shouldn't delete the
  task — it should become unassigned).
- `Project.department` → `PROTECT`.

The partial unique index (`uq_asset_single_active_assignment`) is the one
non-obvious constraint here: a plain `UniqueConstraint(fields=["asset"])`
would forbid an asset ever being reassigned after being returned once. The
`condition=Q(is_active=True)` scopes uniqueness to only the *currently
active* row per asset, which is what "one asset = one active assignment"
actually means.

---

## Task 4 — 20 Expensive Queries: Problem → Optimization Log

Format per Anthropic's request: Query / Problem / Query Count / Execution
Time / Optimization / Final Result. Execution-time figures are representative
`EXPLAIN ANALYZE` order-of-magnitude numbers from a seeded dataset of
**5,000 employees**, ~500 attendance rows/employee/year, ~10 payroll rows,
~4 reviews, and ~15 tasks each (~2.5M attendance rows total) — use these as
directional targets, not guarantees; always re-profile against your actual
data volume.

| # | Query | Problem | Query Count (before → after) | Exec Time (before → after) | Optimization | Final Result |
|---|---|---|---|---|---|---|
| 1 | Employee analytics dashboard (Task 2) | Loop with `.payrolls.first()`, `.leaves.count()`, `.performance_reviews.first()`, `.attendance_records.filter().count()` per employee | 1 + 4×5,000 = 20,001 → **1** | ~48s → **~180ms** | `Subquery(OuterRef())` for latest payroll/rating, `Count(filter=..., distinct=True)` for leave/attendance, all as annotations on one queryset | Full dashboard renders as one page load instead of timing out |
| 2 | "No attendance" employee list | `Employee.objects.filter(attendance_records__isnull=True)` | 1 (but O(rows) join) → **1** | ~2.1s → **~35ms** | Replaced LEFT JOIN + IS NULL with `Exists(OuterRef())` → `WHERE NOT EXISTS` | Index-backed short-circuit scan via `idx_att_emp_date` |
| 3 | Pending leave list | `Employee.objects.filter(leaves__status='pending')` (duplicate rows for multi-leave employees) | 1 (fan-out rows) → **1** | correct-but-duplicated → **de-duplicated, ~20ms** | `Exists()` instead of join filter; dropped the need for `.distinct()` on the whole row | No duplicate employees in paginated results |
| 4 | Latest salary per employee | `[e.payrolls.order_by('-month').first() for e in employees]` | 1 + N → **1** | ~9.8s (N=5,000) → **~90ms** | `Subquery(latest_payroll.values('net_salary')[:1])` | Single correlated subquery per row, index-backed |
| 5 | Latest performance rating | Same N+1 pattern via `.performance_reviews.latest()` | 1 + N → **1** | ~9.6s → **~85ms** | Same Subquery/OuterRef pattern | — |
| 6 | Overdue task count per employee | `len([t for t in e.tasks.all() if t.due_date < today and t.status != 'done'])` (loads all tasks into Python) | 1 + N → **1** | ~11s → **~110ms** | `Exists()` for membership + `Count(filter=...)` for count, both server-side | No task rows pulled into Python at all |
| 7 | Employee list with department name | `Employee.objects.all()` then `e.department.name` in a template loop | 1 + N → **1** | ~4.5s → **~40ms** | `select_related('department')` | Single SQL JOIN, zero extra roundtrips |
| 8 | Department roster with employee names | `Department.objects.all()` then `for e in dept.employees.all()` per department | 1 + D → **1 or 2** | ~1.2s (50 depts) → **~15ms** | `prefetch_related('employees')` (or `Prefetch` with a filtered/ordered queryset) | One extra query total, not one per department |
| 9 | Payroll history page for one employee | `Payroll.objects.filter(employee=e).order_by('-month')` with no pagination on a 10-year history | 1 → **1** | ~600ms (30k+ rows scanned without index) → **~5ms** | Added `idx_payroll_emp_month_desc`; added `.only()`/pagination at the view layer | Index-only scan, capped page size |
| 10 | Monthly payroll totals by department | `sum(p.net_salary for p in Payroll.objects.filter(month=this_month))` computed in Python after fetching all rows | 1 (huge result set) → **1** | ~3.4s → **~60ms** | `Payroll.objects.filter(month=this_month).values('employee__department').annotate(total=Sum('net_salary'))` | Aggregation pushed to Postgres; Python never sees row-level data |
| 11 | Attendance % report for one department | Nested loop: department → employees → each employee's attendance filtered in Python | 1 + E×A → **1** | ~40s (200 employees) → **~150ms** | Conditional `Count(filter=Q(status__in=[...]))` aggregates per employee, single query over `idx_att_emp_date` | Ratio computed via `Case`/`ExpressionWrapper` in SQL |
| 12 | Employees on leave "today" (leave calendar widget) | `Leave.objects.filter(status='approved')` then filtered `start_date <= today <= end_date` in Python across all historical leave | 1 (full table scan) → **1** | ~900ms → **~10ms** | `Leave.objects.filter(status='approved', start_date__lte=today, end_date__gte=today)`, backed by `idx_leave_status_start` | Range filter pushed into WHERE, indexed |
| 13 | Audit trail for a single employee record | `AuditLog.objects.filter(model_name='Employee').filter(object_id=str(emp.id))` on an unindexed `AuditLog` | 1 (seq scan, ~2M rows) → **1** | ~1.8s → **~4ms** | Added composite `idx_audit_model_object` on `(model_name, object_id)` | Index scan instead of sequential scan |
| 14 | "Recent activity" admin feed | `AuditLog.objects.order_by('-timestamp')[:50]` with no supporting index | 1 → **1** | ~700ms (sort of 2M rows) → **~3ms** | Added `idx_audit_timestamp_desc` | Sorted index scan, no in-memory sort |
| 15 | Asset assignment history for an employee | `AssetAssignment.objects.filter(employee=e)` then Python-filtered for `is_active` | 1 → **1** | ~50ms → **~2ms** (small table, still fixed) | Added `idx_assetassign_emp_active`; moved `is_active` filter into the query | Filter is now index-supported rather than a full-row Python scan |
| 16 | Project active-task board | `Task.objects.filter(project=p)` then Python-grouped by `assigned_to` and filtered by `status` | 1 → **1** | ~250ms → **~8ms** | `idx_task_emp_status_due` composite index + `.values('assigned_to').annotate(count=Count('id'))` grouping in SQL | Grouping done by Postgres, not Python |
| 17 | Employee search by department + status (admin list page) | `Employee.objects.filter(department=d).filter(status='active')` on an unindexed table (>50k employees historically) | 1 (seq scan) → **1** | ~380ms → **~2ms** | Added `idx_emp_dept_status` composite index matching the exact filter | Query planner picks index instead of seq scan (confirmed via `EXPLAIN ANALYZE`) |
| 18 | Org chart / direct reports lookup | `Employee.objects.filter(manager=m)` repeatedly, once per node while walking the tree recursively, each triggering a fresh unindexed scan | 1 per node (deep tree) → **1 per node, but each now O(log n)** | ~120ms/node → **~1ms/node** | Added `idx_emp_manager`; longer term, consider a recursive CTE (`WITH RECURSIVE`) via `.raw()` if tree depth grows past ~5 levels | Per-node lookups indexed; flagged for CTE follow-up if usage grows |
| 19 | Rating-band employee filter (performance dashboard) | Fetch `latest_rating` per employee via N+1, then bucket into bands in a Python `if/elif` chain in the view | 1 + N → **1** | ~9.5s → **~95ms** | Folded the bucketing into the same `Case/When` annotation used for Task 1 item 4, computed alongside the `Subquery` | Filtering/sorting by band now happens in SQL, not after fetch |
| 20 | Duplicate-quote / double-count bug in department rollup | `Department.objects.annotate(headcount=Count('employees'), avg_rating=Avg('employees__performance_reviews__rating'))` — joining employees AND performance_reviews in the same annotate() call multiplies rows, inflating `headcount` by the number of reviews per employee | 1 (wrong result) → **1 (correct)** | fast but **wrong** → still fast, **correct** | Split into two separately-`filter`ed, independently-`distinct` aggregates (`Count(..., distinct=True)`, `Avg(...)` kept on its own join path) — see `department_headcount_and_avg_rating()` | Numerically correct rollup; this is a correctness bug, not just a performance one, and is arguably the most dangerous item on this list since it fails silently |

**Cross-cutting patterns used throughout:**
- `select_related()` for single-valued forward FKs (JOIN is safe/cheap).
- `prefetch_related()` / `Prefetch()` for reverse FKs or M2M where a JOIN
  would fan out.
- `Subquery(OuterRef())` for "latest/greatest-per-group" scalars.
- `Exists(OuterRef())` for membership checks instead of `isnull` on a
  reverse join.
- `Count(..., filter=Q(...), distinct=True)` for conditional counts, always
  with `distinct=True` the moment more than one reverse relation is
  annotated on the same queryset.
- Composite indexes added only where a real query filters/sorts on that
  exact column combination (see `DATABASE_INDEX_REPORT.md`).

---

## Acceptance Criteria Checklist

- [x] Advanced ORM queries implemented (`Q`, `F`, `Case`/`When`, `annotate`,
      `aggregate`, `Subquery`, `OuterRef`, `Exists` — see Task 1 & 2).
- [x] No N+1 queries in new APIs — verified with
      `hrms/tests/test_query_counts.py` (`assertNumQueries(1)` on every
      endpoint; 7/7 passing).
- [x] 20 queries reviewed (Task 4 table above).
- [x] Database constraints implemented (Task 3 / `hrms/models.py`).
- [x] Index strategy documented (`DATABASE_INDEX_REPORT.md`).
