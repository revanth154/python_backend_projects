import django_filters
from employees.models import Employee

class EmployeeFilter(django_filters.FilterSet):
    # Support filtering by department name
    department_name = django_filters.CharFilter(field_name='department__name', lookup_expr='iexact')
    
    # Support salary range filters
    salary__gte = django_filters.NumberFilter(field_name='salary', lookup_expr='gte')
    salary__lte = django_filters.NumberFilter(field_name='salary', lookup_expr='lte')
    
    # Support joining date range filters
    joining_date__gte = django_filters.DateFilter(field_name='joining_date', lookup_expr='gte')
    joining_date__lte = django_filters.DateFilter(field_name='joining_date', lookup_expr='lte')
    
    status = django_filters.CharFilter(field_name='status', lookup_expr='iexact')
    designation = django_filters.CharFilter(field_name='designation', lookup_expr='icontains')

    class Meta:
        model = Employee
        fields = [
            'department', 'department_name', 'status', 'designation', 
            'salary', 'salary__gte', 'salary__lte', 
            'joining_date', 'joining_date__gte', 'joining_date__lte'
        ]
