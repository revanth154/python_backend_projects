from django.urls import path

from . import api_views
from .queries_task2 import get_employee_analytics_api_view

app_name = "hrms"

urlpatterns = [
    path("employees/no-attendance/", api_views.EmployeesWithNoAttendanceView.as_view(),
         name="employees-no-attendance"),
    path("employees/pending-leave/", api_views.EmployeesWithPendingLeaveView.as_view(),
         name="employees-pending-leave"),
    path("employees/latest-salary/", api_views.EmployeesWithLatestSalaryView.as_view(),
         name="employees-latest-salary"),
    path("employees/latest-performance/", api_views.EmployeesWithLatestPerformanceView.as_view(),
         name="employees-latest-performance"),
    path("employees/overdue-tasks/", api_views.EmployeesWithOverdueTasksView.as_view(),
         name="employees-overdue-tasks"),

    # Task 2 - single optimized analytics endpoint
    path("analytics/employees/", get_employee_analytics_api_view().as_view(),
         name="employee-analytics"),
]
