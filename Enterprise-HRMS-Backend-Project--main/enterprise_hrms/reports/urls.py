from django.urls import path
from .views import EmployeeReportView, DepartmentReportView, AttendanceReportView, PayrollReportView

urlpatterns = [
    path('employee/', EmployeeReportView.as_view(), name='report-employee'),
    path('department/', DepartmentReportView.as_view(), name='report-department'),
    path('attendance/', AttendanceReportView.as_view(), name='report-attendance'),
    path('payroll/', PayrollReportView.as_view(), name='report-payroll'),
]
