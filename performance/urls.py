from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views
from .analytics import (
    CompanyAnalyticsView,
    DashboardView,
    DepartmentPerformanceReportView,
    EmployeePerformanceReportView,
)

app_name = "performance"

router = DefaultRouter()
router.register(r"cycles", views.PerformanceCycleViewSet, basename="cycle")
router.register(r"goals", views.GoalViewSet, basename="goal")
router.register(r"reviews", views.PerformanceReviewViewSet, basename="review")

urlpatterns = [
    path("", include(router.urls)),

    # Reports & Analytics (Module 7)
    path(
        "reports/employee/<int:employee_id>/<int:cycle_id>/",
        EmployeePerformanceReportView.as_view(),
        name="employee-report",
    ),
    path(
        "reports/department/<int:department_id>/<int:cycle_id>/",
        DepartmentPerformanceReportView.as_view(),
        name="department-report",
    ),
    path(
        "reports/company/<int:cycle_id>/",
        CompanyAnalyticsView.as_view(),
        name="company-analytics",
    ),

    # Dashboard (Module 8)
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
]
