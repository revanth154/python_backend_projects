"""
Read-side query helpers demonstrating:
  - Aggregations (Count, Sum, Avg)
  - Conditional expressions (Case/When, filter=Q(...))
  - Database functions (TruncMonth, Coalesce, ExtractYear)
  - select_related / prefetch_related for query-count optimization

These are the queries analyzed with EXPLAIN ANALYZE in Task 3 — see
management/commands/explain_queries.py and
POSTGRESQL_OPTIMIZATION_REPORT.md.
"""

from django.db.models import (
    Avg,
    Case,
    Count,
    DecimalField,
    F,
    Q,
    Sum,
    When,
)
from django.db.models.functions import Coalesce, TruncMonth

from core.models import Attendance, Employee, LeaveRequest, Payroll


def attendance_summary_per_employee(year: int, month: int):
    """
    Conditional expressions + aggregation:
    Present / Absent / Half-day counts per employee for a given month,
    computed in a single query instead of N+1 Python loops.
    """
    return (
        Attendance.objects.filter(
            attendance_date__year=year, attendance_date__month=month
        )
        .values("employee_id", "employee__first_name", "employee__last_name")
        .annotate(
            present_days=Count(Case(When(status=Attendance.Status.PRESENT, then=1))),
            absent_days=Count(Case(When(status=Attendance.Status.ABSENT, then=1))),
            half_days=Count(Case(When(status=Attendance.Status.HALF_DAY, then=1))),
            leave_days=Count(Case(When(status=Attendance.Status.ON_LEAVE, then=1))),
        )
        .order_by("employee_id")
    )


def department_payroll_cost(year: int, month: int):
    """
    Aggregation across a join: total net payroll cost per department for
    a given pay period, plus average salary — used by Finance dashboards.
    """
    return (
        Payroll.objects.filter(year=year, month=month)
        .values("employee__department__name")
        .annotate(
            total_net=Sum("net_amount"),
            avg_net=Avg("net_amount"),
            headcount=Count("employee", distinct=True),
        )
        .order_by("-total_net")
    )


def monthly_payroll_trend():
    """Database function: TruncMonth for a time-series rollup."""
    return (
        Payroll.objects.annotate(period=TruncMonth("processed_at"))
        .values("period")
        .annotate(total_net=Sum("net_amount"))
        .order_by("period")
    )


def employees_with_low_leave_balance(threshold: int = 3):
    """
    Simple filtered aggregation used before approving further leave
    requests — flags anyone close to running out of balance.
    """
    return Employee.objects.filter(is_active=True, leave_balance__lte=threshold).order_by(
        "leave_balance"
    )


def leave_request_counts_by_status():
    """Count(..., filter=Q(...)) conditional aggregation in one query."""
    return LeaveRequest.objects.aggregate(
        pending=Count("id", filter=Q(status=LeaveRequest.Status.PENDING)),
        approved=Count("id", filter=Q(status=LeaveRequest.Status.APPROVED)),
        rejected=Count("id", filter=Q(status=LeaveRequest.Status.REJECTED)),
        cancelled=Count("id", filter=Q(status=LeaveRequest.Status.CANCELLED)),
    )


def payroll_net_with_coalesced_bonus():
    """
    Database function: Coalesce guards against NULL bonus/deductions in
    legacy rows, and F() expressions push the arithmetic into SQL instead
    of doing it in Python after fetching every row.
    """
    return Payroll.objects.annotate(
        computed_net=Coalesce(F("base_amount"), 0, output_field=DecimalField())
        + Coalesce(F("bonus"), 0, output_field=DecimalField())
        - Coalesce(F("deductions"), 0, output_field=DecimalField())
    )


def employees_with_related_data_optimized():
    """
    select_related (single JOIN for FK) + prefetch_related (separate
    batched query for reverse FK) to avoid N+1 queries when rendering an
    employee list with department + recent payroll history.
    """
    return (
        Employee.objects.select_related("department")
        .prefetch_related("payroll_records", "leave_requests")
        .filter(is_active=True)
    )
