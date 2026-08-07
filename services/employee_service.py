from django.db.models import Q
from django.core.paginator import Paginator
from employees.models import Employee

class EmployeeService:
    @staticmethod
    def get_employee_queryset(search_params):
        # Base query optimized to select department and prefetch skills
        queryset = Employee.objects.select_related('department').prefetch_related('skills').all()

        search_query = search_params.get('search', '').strip()
        department_filter = search_params.get('department', '').strip()
        status_filter = search_params.get('status', '').strip()

        # Combined filters: Name, Email, and ID searches
        if search_query:
            queryset = queryset.filter(
                Q(first_name__icontains=search_query) |
                Q(last_name__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(employee_id__icontains=search_query)
            )

        if department_filter:
            if department_filter.isdigit():
                queryset = queryset.filter(department_id=int(department_filter))
            else:
                queryset = queryset.filter(department__name__icontains=department_filter)

        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset.order_by('-created_at')

    @staticmethod
    def get_employee_list(search_params, page_number, page_size=20):
        queryset = EmployeeService.get_employee_queryset(search_params)
        # Apply pagination (default to 20 records per page)
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page_number)
        return page_obj

    @staticmethod
    def get_employee_detail(employee_pk):
        return Employee.objects.select_related('department', 'profile').prefetch_related('skills').filter(pk=employee_pk).first()
