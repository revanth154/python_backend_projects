# Advanced Python for Enterprise Django — HRMS

**Date:** 07-09-2026
**Priority:** Critical
**Duration:** 8+ Hours
**Status:** Complete

This document is the deliverable for the "Advanced Python for Enterprise
Django" task. It summarizes what was built for each task, where the code
lives, and — for Task 7 — a full before/problem/refactoring/after/performance
breakdown for five refactored HRMS functions.

All code is runnable standard-library Python (no Django install required to
review it), structured so it drops into a Django project's `hrms` app with
minimal adjustment (the repository/store classes are `Protocol`-typed stand-ins
for what would normally be Django models / QuerySets).

```
hrms_advanced_python/
├── PYTHON_ADVANCED_REFACTORING.md      <- this file
├── requirements.txt
├── hrms/
│   ├── utils/functional_utils.py       <- Task 1
│   ├── decorators/__init__.py          <- Task 2
│   ├── context_managers/__init__.py    <- Task 3
│   ├── exceptions/__init__.py          <- Task 4
│   ├── dto/__init__.py                 <- Task 5 (dataclasses)
│   ├── services/leave_service.py       <- Task 5 (type hints in practice)
│   ├── performance/data_structures.py  <- Task 6
│   └── refactoring/
│       ├── before.py                   <- Task 7 (originals)
│       └── after.py                    <- Task 7 (refactored)
└── tests/                              <- 47 passing tests covering all of the above
```

Run the tests yourself:

```bash
pip install -r requirements.txt
PYTHONPATH=. pytest tests/ -v
```

---

## Task 1 — Advanced Python Functions

File: `hrms/utils/functional_utils.py`

| Construct | HRMS use case | Function |
|---|---|---|
| `**kwargs` | Build a dynamic employee filter from arbitrary field criteria | `build_employee_filter` |
| `*args` / `**kwargs` | Merge N audit-context dicts with explicit overrides; notify N recipients | `combine_audit_context`, `dispatch_notification` |
| `lambda` | Throwaway sort/key functions for employee ordering and top-earner ranking | `sort_employees`, `top_earners` |
| `map()` | Extract net-pay figures from a payslip batch; normalize emails | `payslip_net_amounts`, `normalize_employee_emails` |
| `filter()` | Active employees, pending leave requests, overdue assets | `active_employees`, `pending_leave_requests`, `overdue_assets` |
| `zip()` | Pair employees with newly assigned managers; prorate salaries against per-employee factors | `pair_employees_with_managers`, `compute_prorated_salaries` |
| `enumerate()` | Numbered payslip line items; locate the first rejection in an approval chain | `number_payslip_lines`, `find_first_rejected_index` |

Each function picks the construct that most directly expresses the intent —
e.g. `zip()` for two already-aligned parallel sequences instead of a manual
index loop, `set` membership via `filter()`'s predicate instead of nested
loops (see Task 7, function 2, for what happens when this isn't done).

---

## Task 2 — Decorators

File: `hrms/decorators/__init__.py`

Four composable decorators, all built with `functools.wraps` so
`__name__`/`__doc__`/signature survive decoration:

- **`@require_permission("leave.approve")`** — pulls the acting user off
  `request.user` or a `user=` kwarg, checks `user.has_perm(...)` for every
  listed permission, raises `PermissionDenied` (HTTP 403) otherwise.
- **`@audit_action("LEAVE_APPROVED")`** — logs a structured
  `AUDIT_SUCCESS` / `AUDIT_FAILURE` entry (action, function, user id, bound
  arguments) around every call; this is the hook point for writing to a real
  `AuditLog` model.
- **`@timed_execution`** (and `@timed_execution_threshold(max_ms)`) — logs
  wall-clock execution time; the threshold variant only warns when a call
  breaches an SLA, useful for payroll/report jobs.
- **`@validate_business_rules(rule1, rule2, ...)`** — runs arbitrary
  `(*args, **kwargs) -> Optional[str]` rule callables against the same
  arguments the decorated function receives, raising `BusinessRuleViolation`
  (422) with every violated reason if any rule returns a truthy string.

They stack in the order you'd expect:

```python
@audit_action("LEAVE_APPROVED")
@timed_execution
@require_permission("leave.approve")
@validate_business_rules(leave_request_is_pending, leave_dates_are_valid)
def approve_leave(self, dto: LeaveRequestDTO, *, user: User) -> LeaveBalance:
    ...
```

See `hrms/services/leave_service.py` for this exact pattern wired up end to
end (permission check → audit → timing → business validation → domain logic).

---

## Task 3 — Context Managers

File: `hrms/context_managers/__init__.py`

Two class-based managers (explicit `__enter__` / `__exit__`, as required),
plus one `@contextlib.contextmanager`-based function for comparison:

- **`PayrollProcessingLock`** — `__enter__` refuses to start if the payroll
  run is already `COMPLETED`/`PROCESSING` (raises
  `PayrollAlreadyProcessedError`), otherwise flips it to `PROCESSING`.
  `__exit__` flips it to `COMPLETED` on success or `FAILED` on any exception
  — and always re-raises (`return False`) so callers still see the error.
  This replaces a common bug pattern: a payroll run left stuck in
  `"PROCESSING"` forever because a mid-block exception skipped the manual
  status update.
- **`WorkflowTransaction`** — validates a requested state transition against
  an allowed-transitions map on `__enter__` (raising
  `InvalidWorkflowStateError` if disallowed), applies it optimistically, and
  rolls the object's state back to its original value on `__exit__` if the
  block raised — so a failed notification after a state change can't leave
  the record in a state nothing actually confirmed.
- **`leave_balance_reservation`** (function-based) — reserves leave days for
  the duration of the block and automatically releases the reservation if
  the block fails, converting it into a real deduction only on success.

---

## Task 4 — Custom Exceptions

File: `hrms/exceptions/__init__.py`

A single root, `HRMSError`, with per-domain base classes
(`EmployeeError`, `PayrollError`, `LeaveError`, `AssetError`, `WorkflowError`)
and the five required concrete exceptions:

```
HRMSError
├── EmployeeError
│   └── EmployeeNotFoundError        (404)
├── PayrollError
│   └── PayrollAlreadyProcessedError (409)
├── LeaveError
│   └── InsufficientLeaveBalanceError(422)
├── AssetError
│   └── AssetAlreadyAssignedError    (409)
└── WorkflowError
    └── InvalidWorkflowStateError    (409)
```

Every exception carries a stable machine-readable `.code`, a suggested
`.http_status`, and a `.context` dict of structured details, plus a
`.to_dict()` for a DRF exception handler to serialize directly:

```python
except HRMSError as exc:
    return Response(exc.to_dict(), status=exc.http_status)
```

Catching `HRMSError` anywhere in the stack (middleware, a DRF exception
handler, a Celery task wrapper) catches *every* domain error uniformly,
while call sites that care about one specific failure can still catch e.g.
just `InsufficientLeaveBalanceError`.

---

## Task 5 — Dataclasses & Type Hints

Files: `hrms/dto/__init__.py`, `hrms/services/leave_service.py`

Dataclasses used for DTOs/config objects:

- `LeaveRequestDTO` (frozen) — immutable API-layer input, with a
  `requested_days` property and `__post_init__` structural validation
  (end before start is a data error, not a business rule).
- `PayslipLineItem` (frozen) / `PayslipDTO` (mutable during construction) —
  a payslip built incrementally via `add_earning` / `add_deduction`, exposing
  `gross_pay` / `total_deductions` / `net_pay` as computed properties.
- `PayrollRunConfig` (frozen) — replaces what used to be five positional
  booleans/dates on a service method signature with one self-documenting,
  keyword-extensible object.
- `AssetAssignmentDTO` (frozen).

`hrms/services/leave_service.py` shows type hints applied to real service
methods (`LeaveService.request_leave`, `.approve_leave`), including
`Optional[...]`, `Dict[str, Any]`, and return types — combined with the
decorators from Task 2 and the exceptions from Task 4.

---

## Task 6 — Python Performance

File: `hrms/performance/data_structures.py`

### Conceptual comparison

| Type | Ordered | Mutable | Duplicates | Typical HRMS use | Membership test |
|---|---|---|---|---|---|
| `list` | Yes | Yes | Yes | Ordered collection you'll index/slice/sort (e.g. payslip line items in display order) | O(n) |
| `tuple` | Yes | No | Yes | Fixed-size records, dict keys, safe return values (e.g. `(employee_id, name)` pairs) | O(n) |
| `set` | No | Yes | No | Fast membership tests / set algebra (e.g. "which employee IDs are in both the payroll batch and active-employee set") | O(1) average |
| `dict` | Insertion | Yes | Unique keys | O(1) lookup by natural key (`employee_id -> record`) instead of scanning a list | O(1) average (key) |
| generator | N/A (streamed) | N/A | N/A | Large/streamed datasets (millions of attendance rows) where materializing the whole thing wastes memory | N/A |

### Measured results

Running `python -m hrms.performance.data_structures` on this machine (n =
200,000 for the timing benchmarks, n = 100,000 for memory):

```
Membership test (list vs set):     list ≈ 1.38ms   | set ≈ 0.0011ms   (list is worst-case: last element)
Lookup by key (list scan vs dict): list ≈ 4.67ms    | dict ≈ 0.003ms
Memory footprint (bytes):          list 800,056 | tuple 800,040 | set 4,194,520 | dict 5,242,960
```

Takeaways for the HRMS codebase:
- Any "is this employee_id in the currently-on-leave pool" check should use
  a `set`, not `in` on a `list` — this shows up constantly in clock-in/out
  validation and payroll eligibility checks.
- Any "look up employee by id" pattern should go through a `dict` (or a
  Django `.get(pk=...)`/`in_bulk()`), never a linear scan over a QuerySet
  result cast to a list.
- Sets/dicts trade memory for speed — for genuinely huge one-off scans
  where memory is tighter than CPU time, a generator pipeline (below) is
  the better trade.

### Generator-based large data processing

`read_attendance_rows`, `late_clock_ins`, `batched`, and
`running_payroll_total` are all generators. Chained together —
`late_clock_ins(read_attendance_rows(file), "09:15")` — they process an
attendance export of any size one row at a time, never holding the full
parsed or filtered dataset in memory. `batched()` is used to chunk a large
payroll run into fixed-size batches (e.g. 500 employees) for bulk DB writes,
so one failure only requires retrying one batch instead of the whole run.

---

## Task 7 — Refactoring Exercise

Full before/after code: `hrms/refactoring/before.py` and
`hrms/refactoring/after.py`. Both are covered by the test suite in
`tests/test_dto_and_refactoring.py`.

### 1. `calc_salary` → `compute_net_salary`

**Before**
```python
def calc_salary(emp):
    if emp is not None:
        if emp["status"] == "active":
            if emp["type"] == "full_time":
                base = emp["base_salary"]
                if emp["years"] > 5:
                    base = base * 1.1
                else:
                    if emp["years"] > 2:
                        base = base * 1.05
                tax = base * 0.2
                final = base - tax
                return final
            else:
                if emp["type"] == "part_time":
                    ...
    return 0
```

**Problem**
- Four levels of nested `if`, hard to see the actual business logic through
  the indentation.
- Magic numbers (`1.1`, `1.05`, `0.2`) with no names — impossible to tell
  what they mean without reverse-engineering the surrounding condition.
- Dict-based `emp` with no type/shape guarantee — a typo'd key fails at
  runtime, deep inside the nesting.
- Implicit `0` return on the "no matching branch" path is easy to miss and
  easy to accidentally trigger (e.g. an unrecognized `employment_type`
  silently returns a salary of zero instead of raising).
- Uses `float` arithmetic for money at all, `Decimal` should be used instead
  (a smaller point, but real for payroll code).

**Refactoring**
- Flattened to early-return guard clauses.
- Named constants: `TENURE_BONUS_TIERS`, `FLAT_TAX_RATE`.
- `Employee` is now a typed `@dataclass`, so every field access is checked
  by mypy/pyright, not just at runtime.
- Extracted `_tenure_multiplier()` as its own small, testable function.
- Switched to `Decimal` for all monetary math.

**After**
```python
def compute_net_salary(employee: Optional[Employee]) -> Decimal:
    if employee is None or employee.status != "active":
        return Decimal("0")
    if employee.employment_type == "full_time":
        gross = employee.base_salary * _tenure_multiplier(employee.years_of_service)
    elif employee.employment_type == "part_time":
        gross = employee.hours_worked * employee.hourly_rate
    else:
        return Decimal("0")
    return gross - (gross * FLAT_TAX_RATE)
```

**Performance**: no asymptotic change (both are O(1)) — this refactor is
purely about correctness and readability, not speed. The `Decimal` switch is
marginally slower per-operation than `float` but eliminates floating-point
rounding errors in payroll, which is the correct trade for money.

---

### 2. `find_matching_employees` → `employees_in_departments`

**Before**
```python
def find_matching_employees(employees, department_ids):
    result = []
    for emp in employees:
        for dept_id in department_ids:
            if emp["department_id"] == dept_id:
                result.append(emp)
    return result
```

**Problem**: nested loop over `employees` (n) × `department_ids` (m) is
O(n·m). For a "find everyone in these 20 departments" query against a
10,000-employee table, that's 200,000 comparisons for what should be a
lookup.

**Refactoring**: convert `department_ids` to a `set` once, then a single
pass over `employees` with an O(1) average membership check per employee —
O(n + m) overall.

**After**
```python
def employees_in_departments(employees, department_ids):
    wanted: Set[int] = set(department_ids)
    return [emp for emp in employees if emp["department_id"] in wanted]
```

**Performance**: for n = 10,000 employees and m = 20 department ids, this
goes from ~200,000 comparisons to ~10,020 (10,000 membership checks + 20 set
insertions) — a ~20x reduction in comparison count in this example, growing
linearly with `m` (the original scales with `n·m`, the refactor with
`n + m`).

---

### 3. `process_leave` → `LeaveApprovalService.approve`

**Before**: one 20-line function that does employee lookup, balance lookup
(via a hand-rolled if/elif per leave type), validation, persistence (two DB
calls), string-concatenation email formatting, and sending — all mixed
together, with `print()` calls standing in for error handling and `None`
used as the "something went wrong" signal for every failure mode.

**Problem**
- Impossible to unit test the balance-checking logic without a real (or
  heavily mocked) `db` and `mailer`.
- `print()`+`return None` means callers can't distinguish "employee not
  found" from "insufficient balance" — both look identical to the caller.
- String concatenation for the email body is fragile and hard to update.
- Adding a third leave type means editing an `if/elif` chain buried inside
  an unrelated function.

**Refactoring**: split into a `LeaveApprovalService` class with focused
private helpers (`_get_employee_or_raise`, `_check_balance_or_raise`,
`_notify`) and one public `approve()` that orchestrates them; replaced
`print`+`None` with the Task 4 exceptions (`EmployeeNotFoundError`,
`InsufficientLeaveBalanceError`); typed the `db`/`mailer` dependencies as
`Protocol`s so tests can supply lightweight fakes instead of real
DB/mail infrastructure.

**After** (excerpt)
```python
def approve(self, emp_id, start, end, leave_type) -> LeaveApprovalResult:
    employee = self._get_employee_or_raise(emp_id)
    days = (end - start).days + 1
    self._check_balance_or_raise(emp_id, leave_type, days)
    self.db.deduct_balance(emp_id, leave_type, days)
    self.db.save_leave_request(emp_id, start, end, leave_type)
    self._notify(employee, start, end, leave_type, days)
    return LeaveApprovalResult(employee_name=employee["name"], days=days, leave_type=leave_type)
```

**Performance**: identical DB call count and complexity to the original
(this refactor targets maintainability/testability, not speed) — but it's
now trivial to add `@audit_action` / `@timed_execution` / `@require_permission`
decorators on `approve()` for free, which the original's shape made awkward.

---

### 4. `total_payroll_cost`

**Before**
```python
def total_payroll_cost(db, month, year):
    all_payslips = db.get_all_payslips()   # every payslip, ever
    total = 0
    for p in all_payslips:
        if p["month"] == month and p["year"] == year:
            total = total + p["net_pay"]
    return total
```

**Problem**: `get_all_payslips()` loads the *entire* payslip history into
memory just to filter down to one month — for a company with years of
payroll history, this is a memory and I/O disaster that gets slower every
month forever, regardless of how small the target period's actual result
set is.

**Refactoring**: push the filter down to the data source
(`iter_payslips_for_period(month, year)` — in real Django this would be
`Payslip.objects.filter(month=month, year=year).iterator()`), and sum over a
generator expression instead of an intermediate list.

**After**
```python
def total_payroll_cost(db: PayslipStore, month: int, year: int) -> Decimal:
    payslips = db.iter_payslips_for_period(month, year)
    return sum((Decimal(str(p["net_pay"])) for p in payslips), Decimal("0"))
```

**Performance**: changes the complexity from O(total historical payslips)
to O(payslips in the target period) — for a company 5 years in with monthly
payroll, that's the difference between scanning ~60 months of data and
scanning 1. Memory usage drops from "everything" to "one period, streamed."

---

### 5. `assign_asset`

**Before**
```python
def assign_asset(asset_id, emp_id, db):
    try:
        ...
        return True
    except:
        return False
```

**Problem**
- Bare `except:` swallows *everything* — a genuine bug (e.g. a typo'd dict
  key raising `KeyError`) is silently reported as "assignment failed" with
  no trace of why, indistinguishable from "asset already assigned."
- Boolean return contract means the caller has to guess which of several
  possible failure reasons occurred.
- Manual `open(...).write(...)` file logging with no rotation, no
  structured fields, and a resource leak risk if `write()` raised before
  `close()` (mitigated here only by luck, not the `try/except` structure).

**Refactoring**: removed the bare except entirely — real bugs now propagate
instead of being hidden. Replaced the boolean contract with the Task 4
exceptions (`AssetAlreadyAssignedError`, `EmployeeNotFoundError`) so callers
can branch on *why* it failed. Replaced hand-rolled file I/O with the
standard `logging` module.

**After**
```python
def assign_asset(asset_id: int, emp_id: int, db: AssetStore) -> None:
    asset = db.get_asset(asset_id)
    if asset is None:
        raise EmployeeNotFoundError(employee_id=emp_id, detail="Asset lookup failed")
    if asset.get("assigned_to") is not None:
        raise AssetAlreadyAssignedError(asset_id=asset_id, assigned_to=asset["assigned_to"])
    employee = db.get_employee(emp_id)
    if employee is None:
        raise EmployeeNotFoundError(employee_id=emp_id)
    asset["assigned_to"] = emp_id
    db.save_asset(asset)
    logger.info("Asset %s assigned to employee %s.", asset_id, emp_id)
```

**Performance**: no change in call count or complexity — this refactor is
entirely about error-handling correctness (no more masked bugs) and
observability (structured logging vs. an unmanaged flat file).

---

## Acceptance Criteria

- [x] Custom exceptions implemented — `hrms/exceptions/__init__.py`, all 5
      required classes + hierarchy, covered by `tests/test_exceptions.py`.
- [x] Useful decorators implemented — `hrms/decorators/__init__.py`,
      permission/audit/timing/validation, covered by
      `tests/test_decorators.py`.
- [x] Type hints added to important services —
      `hrms/services/leave_service.py`, `hrms/refactoring/after.py`.
- [x] Large functions refactored — see Task 7 above
      (`hrms/refactoring/before.py` vs `after.py`).
- [x] Generator-based processing used where appropriate —
      `hrms/performance/data_structures.py`
      (`read_attendance_rows`, `late_clock_ins`, `batched`,
      `running_payroll_total`) and `total_payroll_cost` in the refactoring
      exercise.
- [x] Existing tests remain successful — 47/47 tests pass
      (`PYTHONPATH=. pytest tests/ -v`).
