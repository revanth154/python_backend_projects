from django.urls import path

from . import views

urlpatterns = [
    # Rarely changed reference data
    path("departments/", views.department_list, name="department-list"),
    path("designations/", views.designation_list, name="designation-list"),
    path("leave-policies/", views.leave_policy_list, name="leave-policy-list"),
    # Frequently changed aggregates
    path("stats/employees/", views.employee_statistics, name="employee-statistics"),
    path("stats/dashboard/", views.dashboard_statistics, name="dashboard-statistics"),
    path("employees/", views.employee_list, name="employee-list"),
    # Per-employee summaries
    path("employees/<int:employee_id>/attendance-summary/", views.attendance_summary, name="attendance-summary"),
    path("employees/<int:employee_id>/performance-summary/", views.performance_summary, name="performance-summary"),
    # Sensitive — never cached
    path("employees/<int:employee_id>/payroll/", views.payroll_detail, name="payroll-detail"),
    path("employees/<int:employee_id>/bank-detail/", views.bank_detail, name="bank-detail"),
]
