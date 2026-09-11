from django.urls import path
from .views import DashboardView, EmployeeExportView

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="reports-dashboard"),
    path("employees/export/", EmployeeExportView.as_view(), name="reports-employee-export"),
]
