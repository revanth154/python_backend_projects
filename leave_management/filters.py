import django_filters

from .models import LeaveRequest


class LeaveRequestFilter(django_filters.FilterSet):
    employee = django_filters.CharFilter(field_name='employee__employee_code', lookup_expr='iexact')
    department = django_filters.CharFilter(field_name='employee__department__code', lookup_expr='iexact')
    leave_type = django_filters.CharFilter(field_name='leave_type__code', lookup_expr='iexact')
    status = django_filters.ChoiceFilter(field_name='status', choices=LeaveRequest.Status.choices)
    manager = django_filters.CharFilter(field_name='employee__manager__employee_code', lookup_expr='iexact')
    year = django_filters.NumberFilter(field_name='start_date', lookup_expr='year')
    start_date_after = django_filters.DateFilter(field_name='start_date', lookup_expr='gte')
    start_date_before = django_filters.DateFilter(field_name='start_date', lookup_expr='lte')
    end_date_after = django_filters.DateFilter(field_name='end_date', lookup_expr='gte')
    end_date_before = django_filters.DateFilter(field_name='end_date', lookup_expr='lte')

    class Meta:
        model = LeaveRequest
        fields = [
            'employee', 'department', 'leave_type', 'status', 'manager', 'year',
            'start_date_after', 'start_date_before', 'end_date_after', 'end_date_before',
        ]
