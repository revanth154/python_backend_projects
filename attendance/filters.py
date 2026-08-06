import django_filters

from .models import Attendance


class AttendanceFilter(django_filters.FilterSet):

    employee = django_filters.CharFilter(
        field_name="employee__employee_id",
        lookup_expr="icontains",
    )

    employee_name = django_filters.CharFilter(
        field_name="employee__first_name",
        lookup_expr="icontains",
    )

    department = django_filters.CharFilter(
        field_name="employee__department__name",
        lookup_expr="icontains",
    )

    status = django_filters.CharFilter(
        field_name="status",
        lookup_expr="iexact",
    )

    date = django_filters.DateFilter(
        field_name="date",
    )

    from_date = django_filters.DateFilter(
        field_name="date",
        lookup_expr="gte",
    )

    to_date = django_filters.DateFilter(
        field_name="date",
        lookup_expr="lte",
    )

    month = django_filters.NumberFilter(
        field_name="date",
        lookup_expr="month",
    )

    year = django_filters.NumberFilter(
        field_name="date",
        lookup_expr="year",
    )

    minimum_hours = django_filters.NumberFilter(
        field_name="working_hours",
        lookup_expr="gte",
    )

    maximum_hours = django_filters.NumberFilter(
        field_name="working_hours",
        lookup_expr="lte",
    )

    minimum_overtime = django_filters.NumberFilter(
        field_name="overtime_hours",
        lookup_expr="gte",
    )

    class Meta:

        model = Attendance

        fields = [
            "employee",
            "employee_name",
            "department",
            "status",
            "date",
            "from_date",
            "to_date",
            "month",
            "year",
            "minimum_hours",
            "maximum_hours",
            "minimum_overtime",
        ]