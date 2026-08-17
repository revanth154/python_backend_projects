from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"notifications", views.NotificationViewSet, basename="notification")
router.register(r"notification-templates", views.NotificationTemplateViewSet, basename="notification-template")
router.register(r"approval/workflows", views.ApprovalWorkflowViewSet, basename="approval-workflow")
router.register(r"approval/steps", views.ApprovalStepViewSet, basename="approval-step")
router.register(r"approval/requests", views.ApprovalRequestViewSet, basename="approval-request")

urlpatterns = [
    path("", include(router.urls)),

    # Explicit endpoints from the spec
    path("approval/start/", views.ApprovalStartView.as_view(), name="approval-start"),
    path("approval/approve/<int:pk>/", views.ApprovalApproveView.as_view(), name="approval-approve"),
    path("approval/reject/<int:pk>/", views.ApprovalRejectView.as_view(), name="approval-reject"),

    # Reports
    path("reports/pending-approvals/", views.PendingApprovalsReportView.as_view(), name="report-pending-approvals"),
    path("reports/notification-summary/", views.NotificationSummaryReportView.as_view(), name="report-notification-summary"),
    path("reports/approval-turnaround/", views.ApprovalTurnaroundReportView.as_view(), name="report-approval-turnaround"),

    # Dashboard
    path("dashboard/", views.DashboardView.as_view(), name="workflow-dashboard"),
]
