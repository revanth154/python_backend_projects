"""
Business-logic layer that wraps every write path which touches shared,
contended rows in `transaction.atomic()` + `select_for_update()`.

Task 4 requirement: prevent two concurrent HR users from double-booking
the same resource (asset, leave balance, payroll run).

Pattern used everywhere below:

    with transaction.atomic():
        row = Model.objects.select_for_update().get(pk=...)
        # ... validate + mutate ...
        row.save()

`select_for_update()` takes a row-level lock (`SELECT ... FOR UPDATE`) at
the database level. The second concurrent transaction that tries to
select_for_update() the *same row* blocks until the first transaction
commits or rolls back — it does NOT read stale data and does NOT
silently race. Combined with the DB constraints in models.py, this gives
two layers of protection: the lock prevents the race in the common case,
and the constraint (e.g. uniq_active_assignment_per_asset) guarantees
correctness even if the locking discipline is ever bypassed (e.g. a
raw SQL script, a bug, a different codebase touching the same table).
"""

from decimal import Decimal

from django.db import transaction, IntegrityError
from django.utils import timezone

from core.models import Asset, AssetAssignment, Employee, LeaveRequest, Payroll


class AssetAlreadyAssignedError(Exception):
    pass


class InsufficientLeaveBalanceError(Exception):
    pass


class PayrollAlreadyProcessedError(Exception):
    pass


# ---------------------------------------------------------------------------
# Task 4 — Asset assignment
#
# Example Problem: two HR users try to assign the same asset at the same
# time. We lock the Asset row itself (not just the assignment) so that
# both concurrent transactions serialize on the *asset*, then re-check
# for an existing active assignment before creating a new one. The
# partial unique constraint (uniq_active_assignment_per_asset) is the
# final backstop.
# ---------------------------------------------------------------------------
@transaction.atomic
def assign_asset(asset_id: int, employee_id: int) -> AssetAssignment:
    asset = Asset.objects.select_for_update().get(pk=asset_id)

    already_assigned = AssetAssignment.objects.filter(
        asset=asset, returned_at__isnull=True
    ).exists()
    if already_assigned:
        raise AssetAlreadyAssignedError(
            f"Asset {asset.asset_tag} is already assigned to someone."
        )

    employee = Employee.objects.get(pk=employee_id)
    try:
        return AssetAssignment.objects.create(asset=asset, employee=employee)
    except IntegrityError as exc:
        # Backstop: if two transactions somehow both got past the
        # .exists() check (e.g. isolation level was weakened), the
        # partial unique index raises here instead of corrupting data.
        raise AssetAlreadyAssignedError(
            f"Asset {asset.asset_tag} was assigned by someone else first."
        ) from exc


@transaction.atomic
def return_asset(assignment_id: int) -> AssetAssignment:
    assignment = AssetAssignment.objects.select_for_update().get(pk=assignment_id)
    if assignment.returned_at is None:
        assignment.returned_at = timezone.now()
        assignment.save(update_fields=["returned_at"])
    return assignment


# ---------------------------------------------------------------------------
# Task 4 — Leave balance updates
#
# Locks the Employee row so two concurrent leave approvals for the same
# employee cannot both deduct from a stale in-memory leave_balance value
# (classic lost-update / race condition).
# ---------------------------------------------------------------------------
@transaction.atomic
def approve_leave_request(leave_request_id: int) -> LeaveRequest:
    leave_request = LeaveRequest.objects.select_for_update().get(pk=leave_request_id)

    if leave_request.status != LeaveRequest.Status.PENDING:
        return leave_request  # already decided, nothing to do

    employee = Employee.objects.select_for_update().get(pk=leave_request.employee_id)

    if employee.leave_balance < leave_request.days_requested:
        raise InsufficientLeaveBalanceError(
            f"{employee} has {employee.leave_balance} days left, "
            f"requested {leave_request.days_requested}."
        )

    employee.leave_balance -= leave_request.days_requested
    employee.save(update_fields=["leave_balance"])

    leave_request.status = LeaveRequest.Status.APPROVED
    leave_request.decided_at = timezone.now()
    leave_request.save(update_fields=["status", "decided_at"])

    return leave_request


# ---------------------------------------------------------------------------
# Task 4 — Payroll processing
#
# Locks the Employee row for the duration of payroll calculation +
# insert, so that a payroll run and (say) a concurrent salary change for
# the same employee cannot interleave and produce an inconsistent
# net_amount. The (employee, month, year) unique constraint prevents
# double-processing the same pay period even under a locking bug.
# ---------------------------------------------------------------------------
@transaction.atomic
def process_payroll(
    employee_id: int, month: int, year: int, bonus: Decimal = Decimal("0"), deductions: Decimal = Decimal("0")
) -> Payroll:
    employee = Employee.objects.select_for_update().get(pk=employee_id)

    if Payroll.objects.filter(employee=employee, month=month, year=year).exists():
        raise PayrollAlreadyProcessedError(
            f"Payroll for {employee} {month}/{year} already exists."
        )

    base_amount = employee.salary
    net_amount = base_amount + bonus - deductions

    try:
        payroll = Payroll.objects.create(
            employee=employee,
            month=month,
            year=year,
            base_amount=base_amount,
            bonus=bonus,
            deductions=deductions,
            net_amount=net_amount,
            is_processed=True,
            processed_at=timezone.now(),
        )
    except IntegrityError as exc:
        raise PayrollAlreadyProcessedError(
            f"Payroll for {employee} {month}/{year} already exists."
        ) from exc

    return payroll
