from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    AssetViewSet,
    AssetAssignView,
    AssetReturnView,
    MyAssetsView,
    SupportTicketViewSet,
    SoftwareLicenseViewSet,
    DashboardView,
    AssetReportView,
    SupportReportView,
    LicenseReportView,
)

router = DefaultRouter()
router.register(r"assets", AssetViewSet, basename="asset")
router.register(r"support/tickets", SupportTicketViewSet, basename="support-ticket")
router.register(r"licenses", SoftwareLicenseViewSet, basename="software-license")

app_name = "asset_management"

urlpatterns = [
    # Custom asset-assignment endpoints must be registered before the
    # router's generated `assets/<pk>/` pattern is *not* an issue since DRF
    # routers use `<pk>` regex that won't collide with these literal paths,
    # but we still list them explicitly for clarity per the spec.
    path("assets/assign/", AssetAssignView.as_view(), name="asset-assign"),
    path("assets/return/", AssetReturnView.as_view(), name="asset-return"),
    path("assets/my-assets/", MyAssetsView.as_view(), name="asset-my-assets"),

    # Reports & dashboard
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("reports/assets/", AssetReportView.as_view(), name="report-assets"),
    path("reports/support/", SupportReportView.as_view(), name="report-support"),
    path("reports/licenses/", LicenseReportView.as_view(), name="report-licenses"),

    path("", include(router.urls)),
]
