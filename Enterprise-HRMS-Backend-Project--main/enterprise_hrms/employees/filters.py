import django_filters
from .models import Employee


class EmployeeFilter(django_filters.FilterSet):
    min_salary = django_filters.NumberFilter(field_name='salary', lookup_expr='gte')
    max_salary = django_filters.NumberFilter(field_name='salary', lookup_expr='lte')
    joined_after = django_filters.DateFilter(field_name='joining_date', lookup_expr='gte')
    joined_before = django_filters.DateFilter(field_name='joining_date', lookup_expr='lte')

    class Meta:
        model = Employee
        fields = ['department', 'status', 'gender', 'designation', 'min_salary', 'max_salary']
