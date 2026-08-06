from django.urls import path

from .views import DashboardAPIView, dashboard_statistics

urlpatterns = [
    path("", DashboardAPIView.as_view(), name="dashboard"),
    path("statistics/", dashboard_statistics, name="dashboard-statistics"),
]