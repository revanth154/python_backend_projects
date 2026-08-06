import django_filters

from .models import LeaveRequest


class LeaveRequestFilter(django_filters.FilterSet):
    """
    Enterprise Leave Request Filters
    """

    employee = django_filters.CharFilter(
        field_name="employee__employee_id",
        lookup_expr="iexact",
    )

    department = django_filters.NumberFilter(
        field_name="employee__department__id",
    )

    manager = django_filters.NumberFilter(
        field_name="employee__manager__id",
    )

    leave_type = django_filters.NumberFilter(
        field_name="leave_type__id",
    )

    status = django_filters.CharFilter(
        field_name="status",
        lookup_expr="iexact",
    )

    year = django_filters.NumberFilter(
        field_name="start_date__year",
    )

    start_date = django_filters.DateFilter(
        field_name="start_date",
        lookup_expr="gte",
    )

    end_date = django_filters.DateFilter(
        field_name="end_date",
        lookup_expr="lte",
    )

    applied_from = django_filters.DateFilter(
        field_name="created_at",
        lookup_expr="date__gte",
    )

    applied_to = django_filters.DateFilter(
        field_name="created_at",
        lookup_expr="date__lte",
    )

    class Meta:
        model = LeaveRequest

        fields = [
            "employee",
            "department",
            "manager",
            "leave_type",
            "status",
            "year",
            "start_date",
            "end_date",
            "applied_from",
            "applied_to",
        ]