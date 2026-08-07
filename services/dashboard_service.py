from django.core.cache import cache
from django.db.models import Count, Q, Avg, Sum
from datetime import date
from employees.models import Employee
from departments.models import Department
from accounts.models import User

class DashboardService:
    @staticmethod
    def get_admin_dashboard_data():
        cache_key = 'employee_stats'
        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        today = date.today()
        
        # Query 1: Employee General Aggregates (1 query)
        employee_aggs = Employee.objects.aggregate(
            total=Count('id'),
            active=Count('id', filter=Q(status='active')),
            inactive=Count('id', filter=Q(status='inactive')),
            joined_today=Count('id', filter=Q(joining_date=today)),
            joined_this_month=Count('id', filter=Q(joining_date__year=today.year, joining_date__month=today.month)),
            salary_low=Count('id', filter=Q(salary__lt=1200000)),
            salary_medium=Count('id', filter=Q(salary__gte=1200000, salary__lte=2800000)),
            salary_high=Count('id', filter=Q(salary__gt=2800000))
        )

        # Query 2: Department Salary distribution & Headcount Averages (1 query)
        dept_salaries = list(Employee.objects.values('department__name').annotate(
            avg_salary=Avg('salary'),
            total_salary=Sum('salary'),
            count=Count('id')
        ).order_by('-avg_salary'))

        # Query 3: User Role & Active Status aggregates (1 query)
        # Fetching grouped data to compute total/active/inactive users and roles
        user_groups = list(User.objects.values('role', 'is_active').annotate(count=Count('id')))
        
        active_users = sum(item['count'] for item in user_groups if item['is_active'])
        inactive_users = sum(item['count'] for item in user_groups if not item['is_active'])
        
        role_counts = {}
        for item in user_groups:
            role = item['role']
            role_counts[role] = role_counts.get(role, 0) + item['count']

        # Query 4: Departments List (1 query)
        departments = list(Department.objects.all())
        total_departments = len(departments)

        # Query 5: Recent Employees (1 query)
        recent_employees = list(Employee.objects.select_related('department').order_by('-created_at')[:5])

        result = {
            'total_employees': employee_aggs['total'],
            'active_employees': employee_aggs['active'],
            'inactive_employees': employee_aggs['inactive'],
            'joined_today': employee_aggs['joined_today'],
            'joined_this_month': employee_aggs['joined_this_month'],
            'salary_low': employee_aggs['salary_low'],
            'salary_medium': employee_aggs['salary_medium'],
            'salary_high': employee_aggs['salary_high'],
            'dept_salaries': dept_salaries,
            'active_users': active_users,
            'inactive_users': inactive_users,
            'role_counts': role_counts,
            'departments': departments,
            'total_departments': total_departments,
            'recent_employees': recent_employees,
        }

        # Cache the dashboard statistics for 2 minutes
        cache.set(cache_key, result, timeout=120)
        return result

    @staticmethod
    def get_employee_dashboard_data(user):
        # Retrieve logged-in employee specific profile data optimized
        return Employee.objects.select_related('department').filter(employee_id=user.employee_id).first()

