from django.urls import path

from .views import (
    EmployeePDFReport,
    EmployeeExcelReport,
    EmployeeCSVReport,
)

urlpatterns = [

    path(
        "employees/pdf/",
        EmployeePDFReport.as_view(),
    ),

    path(
        "employees/excel/",
        EmployeeExcelReport.as_view(),
    ),

    path(
        "employees/csv/",
        EmployeeCSVReport.as_view(),
    ),
]