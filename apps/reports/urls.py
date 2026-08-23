from django.urls import path
from .views import EmployeeReportView, AttendanceReportView, PayrollReportView

urlpatterns = [
    path("employees/<str:fmt>/", EmployeeReportView.as_view(), name="report-employees"),
    path("attendance/<str:fmt>/", AttendanceReportView.as_view(), name="report-attendance"),
    path("payroll/<str:fmt>/", PayrollReportView.as_view(), name="report-payroll"),
]
