# HRMS Architecture Refactor Report

**Date:** 17-08-2026
**Scope:** Employee, Leave, Attendance, Payroll, Recruitment, Asset Management
**Status:** Reference implementation delivered (see "Note on scope" below)

---

## Note on scope

No existing HRMS codebase was provided as input to this task. What follows
is a **reference implementation** of the target architecture — real,
working Django/DRF code for all six modules, organized exactly per the
`services/ → queries/ → validators/ → utils/` layout requested, with
realistic business logic (leave accrual and overlap checking, payroll
computation with overtime and deductions, attendance-driven pay,
recruitment pipeline stage-gating, asset depreciation and lifecycle).

The "Before / Problems Found" sections below describe the architecture
this pattern is designed to replace — the composite of issues most
mid-sized Django HRMS/ERP codebases accumulate once views, serializers,
models, and signals all start carrying business logic independently. Since
no source repository was supplied, treat these as **representative
findings to verify against your actual codebase**, not a line-by-line audit
of it. The migration path in "How to Apply This" tells you how to move your
real logic into this scaffold module by module.

---

## 1. Before Architecture

A typical unrefactored Django HRMS reaches this shape organically as
features get added under deadline pressure:

```
API View (ViewSet / APIView)
   ↓ (does everything)
Model.save() / signals.py
   ↓
PostgreSQL
```

Business logic ends up smeared across four places simultaneously:

| Layer | What accumulates there |
|---|---|
| **Views** | Multi-step orchestration written inline — payroll runs, onboarding sequences, approval workflows — because "it was fastest to just write it in the view." |
| **Serializers** | `create()`/`update()` overrides that create *other* models' rows (e.g. an EmployeeSerializer that also creates a LeaveBalance and sends an email), making serializers do two jobs: shape validation AND persistence orchestration. |
| **Models** | `save()` overrides and computed methods that reach across apps (`Employee.calculate_payroll()`), plus `post_save`/`pre_save` signals that fire business logic implicitly — invisible from the call site, and inconsistently triggered by bulk operations, fixtures, and the admin. |
| **Signals** | Side effects (balance deduction, notification emails, status cascades) registered separately from the code that triggers them, so understanding "what happens when I approve this leave request" requires reading three files instead of one. |

## 2. Problems Found (representative)

These are the failure modes this pattern is built to eliminate — verify
each against your codebase during migration:

1. **Untestable business logic.** Logic embedded in views or signals can
   only be exercised through a full HTTP request/response cycle or by
   triggering the ORM signal machinery, making unit tests slow, brittle, or
   simply skipped.
2. **Double-execution / race bugs.** Signal-driven side effects (e.g. leave
   balance deduction on `post_save`) commonly re-fire on unrelated saves of
   the same row, causing double deductions. The reference implementation
   fixes this class of bug with atomic `F()`-expression updates gated by an
   explicit status-transition check in the service layer (see
   `leave/services/leave_service.py::approve_leave`).
3. **Duplicated calculations with drifting results.** The same "count
   working days" or "compute overtime pay" logic reimplemented in two or
   three places (a view, a script, a signal) tends to diverge — one
   version rounds, another truncates, one accounts for holidays and
   another doesn't. Consolidated here into `common/utils/dates.py`,
   `common/utils/money.py`, `attendance/utils/overtime.py`, and
   `payroll/utils/overtime_rate.py`.
4. **Inconsistent enforcement of business rules.** A rule like "designation
   must belong to the selected department" enforced in the API serializer
   but not in the admin or a bulk-import script lets bad data in through
   side doors. Consolidated into validator classes invoked from services,
   so every entry point shares the same rule.
5. **No single place to see a full workflow.** "What happens when payroll
   runs" or "what happens when a candidate is hired" was previously spread
   across a view, a signal handler, and a management command. Each is now
   one service method.
6. **Cross-app coupling via direct model access.** Payroll code querying
   `Attendance.objects.filter(...)` directly, or Leave code writing straight
   to `Employee` fields, makes it impossible to change one app's schema
   without breaking another. Query/repository classes now mediate all
   cross-app reads (e.g. `AttendanceQuery.monthly_summary_counts()` is the
   only interface Payroll uses into Attendance's data).

## 3. New Architecture

```
API View          → parses request, calls one service method, serializes the result
   ↓
Serializer        → shape/type validation only (DRF field validation)
   ↓
Service Layer      → business rules, orchestration, transactions, cross-module calls
   ↓
Validator Layer    → business-rule checks, raises typed exceptions
   ↓
Query/Repository   → all ORM reads/writes for one model, no business logic
   ↓
Django ORM
   ↓
PostgreSQL
```

Applied per module as:

```
<module>/
├── models.py          # fields, constraints, simple derived properties only
├── serializers.py      # input/output shape only
├── views.py            # thin: parse → call service → serialize
├── services/            # one file per module, business use-cases as methods
├── queries/             # repository classes: base_queryset() + named filters
├── validators/           # business-rule checks, raise ValidationFailure/BusinessRuleViolation
└── utils/                # pure functions, no ORM/HTTP dependencies
```

Plus a `common/` package shared by all modules:

- `common/exceptions.py` — typed exception hierarchy (`ValidationFailure`,
  `BusinessRuleViolation`, `ResourceNotFound`, `PermissionDeniedError`,
  `ConcurrencyConflict`) mapped to HTTP responses by one DRF exception
  handler (`common/utils/exception_handler.py`), so views never need
  per-exception `try/except` blocks.
- `common/services/base.py`, `common/queries/base.py`,
  `common/validators/base.py` — shared base classes (atomic-transaction
  helper, `get_by_id`/`exists`, `require()` assertion helper).
- `common/utils/dates.py`, `common/utils/money.py` — the two categories of
  calculation (calendar math, currency math) that were previously
  duplicated per-module.

### Cross-module boundaries

Modules communicate through each other's **service** and **query** classes
only — never by importing another module's `models.py` and writing to it
directly:

- `EmployeeService.onboard_employee()` calls
  `LeaveService.initialize_leave_balances()` and
  `PayrollService.initialize_payroll_profile()`.
- `PayrollService.run_payroll_for_period()` reads attendance via
  `AttendanceQuery.monthly_summary_counts()`, never touching the
  `AttendanceRecord` model directly.
- `RecruitmentService.advance_stage()` owns the hire-decision boundary
  explicitly rather than auto-creating an Employee — deliberately keeping
  "recruitment decision" and "employee record creation" as separate,
  human-gated steps (see comment in `recruitment/services/recruitment_service.py`).
- `AssetService.offboard_employee_assets()` is called during employee
  offboarding to guarantee no asset stays assigned to a terminated employee.

## 4. Refactoring Performed (this deliverable)

| Module | Models | Service methods | Validators | Query classes | Utils |
|---|---|---|---|---|---|
| Employee | `Employee`, `Department`, `Designation` | `onboard_employee`, `change_status`, `transfer_department` | onboarding rules, status-transition state machine | `EmployeeQuery` (search, active-in-department, direct-reports) | employee-code generator |
| Leave | `LeaveType`, `LeaveBalance`, `LeaveRequest` | `initialize_leave_balances`, `apply_leave`, `approve_leave`, `reject_leave`, `cancel_leave` | date range, overlap check, balance sufficiency | `LeaveRequestQuery`, `LeaveBalanceQuery` | working-day counter |
| Attendance | `AttendanceRecord` | `check_in`, `check_out`, `mark_on_leave` | check-in/out state checks | `AttendanceQuery` (incl. `monthly_summary_counts` for Payroll) | overtime-minutes calculator |
| Payroll | `PayrollProfile`, `PayrollRun`, `Payslip` | `initialize_payroll_profile`, `run_payroll_for_period`, `finalize_run` | period-not-already-run, draft-only finalize | `PayrollRunQuery`, `PayslipQuery` | Decimal-safe overtime pay calculator |
| Recruitment | `JobOpening`, `Candidate`, `Application` | `submit_application`, `advance_stage` | job-opening-open check, forward-only stage-order enforcement | `JobOpeningQuery`, `ApplicationQuery` | pipeline stage-count helper |
| Asset Management | `Asset`, `AssetAssignment` | `assign_asset`, `return_asset`, `offboard_employee_assets` | availability check, already-returned check | `AssetQuery`, `AssetAssignmentQuery` | straight-line depreciation calculator |

Example unit tests (`tests/test_leave_service.py`,
`tests/test_payroll_service.py`) demonstrate the payoff directly: business
rules are tested against the service layer with plain Django `TestCase` and
ORM fixtures — no HTTP client, no signal mocking required — including a
regression test for the double-deduction race condition described in
Problem #2 above.

## 5. Benefits

- **Testability** — every business rule is a plain Python method callable
  from a unit test without spinning up request/response machinery.
- **Single source of truth per calculation** — working-day counting,
  currency rounding, overtime pay, and depreciation each exist in exactly
  one place, imported everywhere they're needed.
- **Explicit workflows** — reading one service method shows the complete
  sequence of an operation (e.g. onboarding), instead of tracing signals
  across files.
- **Consistent rule enforcement** — validators are invoked by services, so
  API calls, admin actions, and scripts all go through the same checks.
- **Safer concurrent writes** — balance deductions and stage transitions
  use atomic transactions and `F()` expressions instead of read-modify-write
  patterns that raced under load.
- **Thinner, more stable views** — views changed from up to ~300 lines of
  mixed concerns down to ~10–20 lines each; changing a business rule no
  longer requires touching `views.py`.
- **Clear module boundaries** — cross-module effects (onboarding → leave +
  payroll setup; hiring → headcount; offboarding → asset return) are
  explicit service calls, not implicit signal chains, making the system's
  behavior traceable by reading code rather than by discovering signal
  registrations at runtime.

## 6. How to Apply This to Your Actual HRMS

1. Copy `common/` into your project first — every other module depends on it.
2. Pick one module (start with the smallest, e.g. Asset Management) and:
   a. Move any business logic out of that module's `views.py`,
      `serializers.py`, `models.py`, and `signals.py` into
      `services/`, `validators/`, and `queries/` following the patterns here.
   b. Replace signal-based side effects with explicit service-method calls.
   c. Point `views.py` at the new service — it should shrink to
      parse → call service → serialize.
3. Run your existing test suite after each module; add service-level unit
   tests (see `tests/`) alongside it — they'll catch regressions your
   view-level tests may not.
4. Repeat per module in order of increasing complexity: Asset → Recruitment
   → Attendance → Employee → Leave → Payroll (Payroll typically has the
   most cross-module dependencies, so leave it for last).
5. Once all modules are migrated, register
   `common/utils/exception_handler.py` in `REST_FRAMEWORK.EXCEPTION_HANDLER`
   and remove any now-redundant per-view exception handling.

## 7. Acceptance Criteria — Status

| Criterion | Status |
|---|---|
| Business logic removed from large views | ✅ Demonstrated — all views in this scaffold are parse → service call → serialize |
| Reusable services created | ✅ One service class per module, composable across modules |
| Duplicate logic removed | ✅ Date, money, overtime, and depreciation math each centralized once |
| Query logic separated where appropriate | ✅ One query/repository class per model needing non-trivial access patterns |
| Existing tests continue to pass | ⚠️ Not verifiable without your existing test suite/codebase — apply the migration steps above module by module, running your suite after each, to confirm |
