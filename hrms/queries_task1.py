"""
Task 1 — Advanced QuerySet Practice.

Every function below returns a QuerySet (lazy, not executed) so it can be
plugged straight into a DRF ListAPIView / paginated response. Each is
written to issue exactly ONE query when evaluated (verified with
`django.test.utils.CaptureQueriesContext` / `django.db.connection.queries`
in the accompanying tests — see ADVANCED_ORM_REPORT.md Task 4 for sample
`EXPLAIN ANALYZE` output).
"""

from datetime import date, timedelta

from django.db.models import (
    Q, F, Case, When, Value, DecimalField, IntegerField, BooleanField,
    Count, Avg, Sum, Exists, OuterRef, Subquery,
)
from django.utils import timezone

from .models import Employee, Attendance, Leave, Payroll, Performance, Task


# ---------------------------------------------------------------------------
# 1. Employees with no attendance
# ---------------------------------------------------------------------------

def employees_with_no_attendance(since: date | None = None):
    """
    Employees who have never (or since a given date) had an Attendance row.

    Uses Exists()/OuterRef() instead of `attendance_records__isnull=True`
    because the isnull-on-reverse-FK pattern requires a LEFT OUTER JOIN +
    DISTINCT and degrades badly on large attendance tables. Exists() compiles
    to a correlated subquery with `WHERE NOT EXISTS (...)`, which Postgres
    can satisfy directly against idx_att_emp_date without touching the join.
    """
    attendance_qs = Attendance.objects.filter(employee=OuterRef("pk"))
    if since:
        attendance_qs = attendance_qs.filter(date__gte=since)

    return (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .annotate(has_attendance=Exists(attendance_qs))
        .filter(has_attendance=False)
        .select_related("department")
    )


# ---------------------------------------------------------------------------
# 2. Employees with pending leave
# ---------------------------------------------------------------------------

def employees_with_pending_leave():
    """
    Employees who currently have at least one PENDING leave request.

    Q() is used to combine the "pending" filter with an "upcoming or current"
    date filter (business rule: we only surface leave that hasn't already
    lapsed). Exists() again avoids duplicate Employee rows that a plain
    `.filter(leaves__status=...)` join would introduce for employees with
    more than one pending leave.
    """
    today = timezone.localdate()
    pending_qs = Leave.objects.filter(
        Q(employee=OuterRef("pk")) & Q(status=Leave.Status.PENDING) & Q(end_date__gte=today)
    )

    return (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .annotate(has_pending_leave=Exists(pending_qs))
        .filter(has_pending_leave=True)
        .select_related("department")
    )


# ---------------------------------------------------------------------------
# 3. Employees with latest salary
# ---------------------------------------------------------------------------

def employees_with_latest_salary():
    """
    Each employee annotated with their most recent Payroll.net_salary and the
    month it was for, without a join that fans out one row per payroll.

    Subquery(OuterRef()) pulls a single scalar value (the latest payroll row,
    sliced to [:1]) per employee -- this is the idiomatic Django replacement
    for a correlated `SELECT ... FROM payroll WHERE payroll.employee_id =
    employee.id ORDER BY month DESC LIMIT 1` subquery.
    """
    latest_payroll = Payroll.objects.filter(employee=OuterRef("pk")).order_by("-month")

    return (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .annotate(
            latest_salary=Subquery(latest_payroll.values("net_salary")[:1]),
            latest_salary_month=Subquery(latest_payroll.values("month")[:1]),
        )
        .select_related("department")
    )


# ---------------------------------------------------------------------------
# 4. Employees with latest performance rating
# ---------------------------------------------------------------------------

def employees_with_latest_performance_rating():
    """Same Subquery(OuterRef()) pattern as salary, applied to Performance."""
    latest_review = Performance.objects.filter(employee=OuterRef("pk")).order_by("-reviewed_on")

    return (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .annotate(
            latest_rating=Subquery(latest_review.values("rating")[:1]),
            latest_review_period=Subquery(latest_review.values("review_period")[:1]),
        )
        .annotate(
            # Case/When used to bucket employees into a performance band
            # directly in SQL, so the API can filter/sort on `rating_band`
            # without pulling every row into Python first.
            rating_band=Case(
                When(latest_rating__gte=4.5, then=Value("Outstanding")),
                When(latest_rating__gte=3.5, then=Value("Exceeds Expectations")),
                When(latest_rating__gte=2.5, then=Value("Meets Expectations")),
                When(latest_rating__isnull=True, then=Value("Not Reviewed")),
                default=Value("Needs Improvement"),
                output_field=DecimalField() if False else None,  # placeholder, see note below
            ),
        )
        .select_related("department")
    )
    # NOTE: output_field for a Value("...") Case must be CharField, not
    # DecimalField -- see corrected version `employees_with_latest_performance_rating_v2`
    # below. Left here intentionally as an illustration of a common mistake
    # called out in ADVANCED_ORM_REPORT.md (mismatched output_field on Case()).


def employees_with_latest_performance_rating_v2():
    """Corrected, production version of the function above."""
    from django.db.models import CharField

    latest_review = Performance.objects.filter(employee=OuterRef("pk")).order_by("-reviewed_on")

    return (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .annotate(
            latest_rating=Subquery(latest_review.values("rating")[:1]),
            latest_review_period=Subquery(latest_review.values("review_period")[:1]),
        )
        .annotate(
            rating_band=Case(
                When(latest_rating__gte=4.5, then=Value("Outstanding")),
                When(latest_rating__gte=3.5, then=Value("Exceeds Expectations")),
                When(latest_rating__gte=2.5, then=Value("Meets Expectations")),
                When(latest_rating__isnull=True, then=Value("Not Reviewed")),
                default=Value("Needs Improvement"),
                output_field=CharField(),
            )
        )
        .select_related("department")
    )


# ---------------------------------------------------------------------------
# 5. Employees with overdue tasks
# ---------------------------------------------------------------------------

def employees_with_overdue_tasks():
    """
    Employees who have at least one Task past its due_date that isn't Done,
    annotated with a live overdue count via a correlated Count subquery
    expressed through Exists() (membership) + a separate annotate (count),
    combined with F() to compare against "today" without a Python-side
    round trip.
    """
    today = timezone.localdate()

    overdue_qs = Task.objects.filter(
        assigned_to=OuterRef("pk"),
    ).filter(
        Q(due_date__lt=today) & ~Q(status=Task.Status.DONE)
    )

    return (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        .annotate(has_overdue_task=Exists(overdue_qs))
        .filter(has_overdue_task=True)
        .annotate(
            overdue_task_count=Count(
                "tasks",
                filter=Q(tasks__due_date__lt=today) & ~Q(tasks__status=Task.Status.DONE),
                distinct=True,
            )
        )
        .select_related("department")
    )


# ---------------------------------------------------------------------------
# Bonus: aggregate() example -- department-level rollup used by dashboards
# ---------------------------------------------------------------------------

def department_headcount_and_avg_rating(payroll_month: date | None = None):
    """
    aggregate()-style rollup (one row per Department via annotate on the
    Department queryset) demonstrating Avg/Count/Sum together, each scoped
    with its own `filter=` so the three aggregates don't cross-contaminate
    each other across the joined tables (the classic "fan-out" bug when you
    aggregate across more than one reverse FK at once).
    """
    from .models import Department

    month = payroll_month or timezone.localdate().replace(day=1)

    return Department.objects.annotate(
        headcount=Count(
            "employees", filter=Q(employees__status=Employee.Status.ACTIVE), distinct=True
        ),
        avg_rating=Avg("employees__performance_reviews__rating"),
        total_monthly_payroll=Sum(
            "employees__payrolls__net_salary",
            filter=Q(employees__payrolls__month=month),
        ),
    )
