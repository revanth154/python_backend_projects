"""
Task 2 — Complex Employee Analytics.

Returns, per employee, in ONE queryset (one SQL query when evaluated):
  - Employee, Department
  - Current Salary               (Subquery/OuterRef - latest Payroll)
  - Attendance %                 (Case/When counts / total, via aggregate ratio)
  - Leave Count                  (Count with filter, distinct)
  - Performance Rating           (Subquery/OuterRef - latest Performance)
  - Active Projects              (Count distinct over Task -> Project, filtered)

Why this avoids N+1:
  A naive implementation loops `for employee in Employee.objects.all():` and
  then calls `employee.payrolls.last()`, `employee.leaves.count()`, etc.
  inside the loop. For 5,000 employees x 5 related lookups that is 25,000+
  queries. Everything here is expressed as annotations on a single Employee
  queryset, so Postgres computes all of it in one SELECT with correlated
  subqueries / conditional aggregates, and Django issues exactly one query
  when the queryset is evaluated (e.g. by list(), a paginator, or DRF's
  ListAPIView).
"""

from datetime import date, timedelta

from django.db.models import (
    Q, F, Count, Case, When, Value, IntegerField, DecimalField,
    Subquery, OuterRef, ExpressionWrapper,
)
from django.db.models.functions import Cast, Coalesce
from django.utils import timezone

from .models import Employee, Payroll, Performance, Attendance, Task


def employee_analytics_queryset(window_days: int = 90):
    """
    `window_days` controls the attendance-% lookback window (default: last
    90 calendar days). Returns an Employee queryset annotated with every
    field the dashboard needs.
    """
    today = timezone.localdate()
    window_start = today - timedelta(days=window_days)

    # --- Current salary: latest Payroll row per employee -------------------
    latest_payroll = Payroll.objects.filter(employee=OuterRef("pk")).order_by("-month")
    current_salary_sq = Subquery(latest_payroll.values("net_salary")[:1])

    # --- Latest performance rating -----------------------------------------
    latest_review = Performance.objects.filter(employee=OuterRef("pk")).order_by("-reviewed_on")
    performance_rating_sq = Subquery(latest_review.values("rating")[:1])

    qs = (
        Employee.objects.filter(status=Employee.Status.ACTIVE)
        # select_related pulls Department in the SAME query via SQL JOIN
        # (Department is a "single row" forward FK, so a JOIN is correct
        # here -- unlike the reverse/many relations below, which use
        # annotate() precisely to avoid a fan-out JOIN).
        .select_related("department")
        .annotate(
            current_salary=Coalesce(current_salary_sq, Value(0), output_field=DecimalField()),
            performance_rating=performance_rating_sq,

            # --- Attendance %: Case/When to bucket each attendance row as
            # "counted" (present/half-day/wfh) vs "excluded" (holiday), then
            # divide by total working days in the window. Conditional
            # aggregation avoids joining Attendance in a way that would
            # inflate the Employee row count.
            present_days=Count(
                "attendance_records",
                filter=Q(attendance_records__date__gte=window_start)
                & Q(attendance_records__date__lte=today)
                & Q(
                    attendance_records__status__in=[
                        Attendance.Status.PRESENT,
                        Attendance.Status.HALF_DAY,
                        Attendance.Status.WORK_FROM_HOME,
                    ]
                ),
                distinct=True,
            ),
            total_marked_days=Count(
                "attendance_records",
                filter=Q(attendance_records__date__gte=window_start)
                & Q(attendance_records__date__lte=today)
                & ~Q(attendance_records__status=Attendance.Status.HOLIDAY),
                distinct=True,
            ),

            # --- Leave count: approved leaves in the current calendar year.
            leave_count=Count(
                "leaves",
                filter=Q(leaves__status=Leave_status_approved())
                & Q(leaves__start_date__year=today.year),
                distinct=True,
            ),

            # --- Active projects: distinct Projects reachable through this
            # employee's tasks, where the project itself is active.
            active_projects=Count(
                "tasks__project",
                filter=Q(tasks__project__status="active"),
                distinct=True,
            ),
        )
        .annotate(
            attendance_percentage=Case(
                When(total_marked_days=0, then=Value(None)),
                default=ExpressionWrapper(
                    Cast(F("present_days"), output_field=DecimalField(max_digits=5, decimal_places=2))
                    * Value(100)
                    / Cast(F("total_marked_days"), output_field=DecimalField(max_digits=5, decimal_places=2)),
                    output_field=DecimalField(max_digits=5, decimal_places=2),
                ),
                output_field=DecimalField(max_digits=5, decimal_places=2),
            )
        )
        .values(
            "id",
            "employee_code",
            "designation",
            "department__id",
            "department__name",
            "current_salary",
            "attendance_percentage",
            "leave_count",
            "performance_rating",
            "active_projects",
        )
        .order_by("department__name", "employee_code")
    )
    return qs


def Leave_status_approved():
    """Small helper so the filter above reads cleanly; avoids a stray import
    cycle in this illustrative module. In real code just import Leave and use
    Leave.Status.APPROVED directly."""
    from .models import Leave

    return Leave.Status.APPROVED


# ---------------------------------------------------------------------------
# Example DRF view wiring (pagination keeps this safe even for 50k+ employees)
# ---------------------------------------------------------------------------

def get_employee_analytics_api_view():
    """
    Returns a DRF ListAPIView class. Kept as a factory function so this
    module has no hard dependency on `rest_framework` being installed when
    only the queryset function above is needed (e.g. in a management command
    or a test).
    """
    from rest_framework.generics import ListAPIView
    from rest_framework.pagination import PageNumberPagination

    class EmployeeAnalyticsPagination(PageNumberPagination):
        page_size = 50
        max_page_size = 200

    class EmployeeAnalyticsAPIView(ListAPIView):
        """
        GET /api/analytics/employees/?window_days=90

        Single query, paginated. `.values(...)` at the end of the queryset
        means DRF can serialize dicts directly without an extra serializer
        round-trip per row.
        """
        pagination_class = EmployeeAnalyticsPagination

        def get_queryset(self):
            window_days = int(self.request.query_params.get("window_days", 90))
            return employee_analytics_queryset(window_days=window_days)

        def list(self, request, *args, **kwargs):
            queryset = self.filter_queryset(self.get_queryset())
            page = self.paginate_queryset(queryset)
            data = list(page) if page is not None else list(queryset)
            return self.get_paginated_response(data) if page is not None else self._plain_response(data)

        def _plain_response(self, data):
            from rest_framework.response import Response

            return Response(data)

    return EmployeeAnalyticsAPIView
