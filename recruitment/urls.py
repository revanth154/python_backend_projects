from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    JobPositionViewSet,
    CandidateViewSet,
    InterviewViewSet,
    OfferViewSet,
    RecruitmentDashboardAPIView,
    JobReportAPIView,
    CandidateReportAPIView,
    InterviewAnalyticsAPIView,
    ExportCSVAPIView,
    ExportExcelAPIView,
    ExportPDFAPIView,
)

# Router
router = DefaultRouter()

router.register(
    r"jobs",
    JobPositionViewSet,
    basename="job-position",
)

router.register(
    r"candidates",
    CandidateViewSet,
    basename="candidate",
)

router.register(
    r"interviews",
    InterviewViewSet,
    basename="interview",
)

router.register(
    r"offers",
    OfferViewSet,
    basename="offer",
)

urlpatterns = [

    # Dashboard
    path(
        "dashboard/",
        RecruitmentDashboardAPIView.as_view(),
        name="recruitment-dashboard",
    ),

    # Reports
    path(
        "reports/jobs/",
        JobReportAPIView.as_view(),
        name="job-report",
    ),

    path(
        "reports/candidates/",
        CandidateReportAPIView.as_view(),
        name="candidate-report",
    ),

    path(
        "reports/interviews/",
        InterviewAnalyticsAPIView.as_view(),
        name="interview-analytics",
    ),

    # Export Reports
    path(
        "reports/export/csv/",
        ExportCSVAPIView.as_view(),
        name="export-csv",
    ),

    path(
        "reports/export/excel/",
        ExportExcelAPIView.as_view(),
        name="export-excel",
    ),

    path(
        "reports/export/pdf/",
        ExportPDFAPIView.as_view(),
        name="export-pdf",
    ),

    # CRUD APIs
    path(
        "",
        include(router.urls),
    ),
]