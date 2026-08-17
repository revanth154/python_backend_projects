from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Q
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
    ApprovalHistory,
    ApprovalRequest,
    ApprovalStatus,
    ApprovalStep,
    ApprovalWorkflow,
    Notification,
    NotificationTemplate,
)
from .permissions import CanManageWorkflows
from .serializers import (
    ApprovalActionSerializer,
    ApprovalRequestSerializer,
    ApprovalStartSerializer,
    ApprovalStepSerializer,
    ApprovalWorkflowSerializer,
    NotificationCreateSerializer,
    NotificationSerializer,
    NotificationTemplateSerializer,
)
from .services import NotificationService, WorkflowEngine, WorkflowEngineError


# --------------------------------------------------------------------------
# Notifications
# --------------------------------------------------------------------------

class NotificationViewSet(viewsets.ModelViewSet):
    """
    GET  /notifications/            -> current user's notifications (filterable)
    POST /notifications/            -> create a notification (staff only)
    PUT  /notifications/read/{id}/  -> mark one notification as read
    PUT  /notifications/read-all/   -> mark all of the current user's notifications as read
    GET  /notifications/unread-count/
    """
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Notification.objects.filter(user=self.request.user)
        module = self.request.query_params.get("module")
        is_read = self.request.query_params.get("is_read")
        if module:
            qs = qs.filter(module=module)
        if is_read is not None:
            qs = qs.filter(is_read=is_read.lower() == "true")
        return qs

    def get_serializer_class(self):
        if self.action == "create":
            return NotificationCreateSerializer
        return NotificationSerializer

    def create(self, request, *args, **kwargs):
        if not (request.user.is_staff or request.user.is_superuser):
            return Response(
                {"detail": "Only staff can create notifications directly."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().create(request, *args, **kwargs)

    @action(detail=False, methods=["put"], url_path=r"read/(?P<pk>\d+)")
    def mark_read(self, request, pk=None):
        notification = Notification.objects.filter(pk=pk, user=request.user).first()
        if not notification:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        notification.mark_read()
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=["put"], url_path="read-all")
    def mark_all_read(self, request):
        updated = Notification.objects.filter(user=request.user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
        return Response({"marked_read": updated})

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({"unread_count": count})


class NotificationTemplateViewSet(viewsets.ModelViewSet):
    queryset = NotificationTemplate.objects.all()
    serializer_class = NotificationTemplateSerializer
    permission_classes = [CanManageWorkflows]


# --------------------------------------------------------------------------
# Workflow configuration (admin-managed)
# --------------------------------------------------------------------------

class ApprovalWorkflowViewSet(viewsets.ModelViewSet):
    queryset = ApprovalWorkflow.objects.all().prefetch_related("steps")
    serializer_class = ApprovalWorkflowSerializer
    permission_classes = [CanManageWorkflows]


class ApprovalStepViewSet(viewsets.ModelViewSet):
    queryset = ApprovalStep.objects.all()
    serializer_class = ApprovalStepSerializer
    permission_classes = [CanManageWorkflows]


class ApprovalRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only browsing of approval request instances + their immutable history."""
    serializer_class = ApprovalRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = ApprovalRequest.objects.select_related("workflow", "current_step").prefetch_related("history")
        if user.is_superuser or user.is_staff:
            return qs
        return qs.filter(
            Q(requested_by=user)
            | Q(current_step__approver_user=user)
            | Q(current_step__approver_role__user=user)
        ).distinct()


# --------------------------------------------------------------------------
# Approval actions
# --------------------------------------------------------------------------

class ApprovalStartView(APIView):
    """POST /approval/start/ - kick off a workflow instance for a business object."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ApprovalStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        workflow = ApprovalWorkflow.objects.filter(pk=data["workflow_id"], is_active=True).first()
        if not workflow:
            return Response({"detail": "Active workflow not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            approval_request = WorkflowEngine.start(
                workflow=workflow,
                requested_by=request.user,
                module=data["module"],
                reference_type=data["reference_type"],
                reference_id=data["reference_id"],
            )
        except WorkflowEngineError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ApprovalRequestSerializer(approval_request).data, status=status.HTTP_201_CREATED)


class ApprovalApproveView(APIView):
    """PUT /approval/approve/{id}/ - approve the current step of a request."""
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        approval_request = ApprovalRequest.objects.filter(pk=pk).first()
        if not approval_request:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = ApprovalActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            approval_request = WorkflowEngine.approve(
                approval_request, request.user, remarks=serializer.validated_data.get("remarks", "")
            )
        except WorkflowEngineError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ApprovalRequestSerializer(approval_request).data)


class ApprovalRejectView(APIView):
    """PUT /approval/reject/{id}/ - reject the current step of a request."""
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        approval_request = ApprovalRequest.objects.filter(pk=pk).first()
        if not approval_request:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = ApprovalActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            approval_request = WorkflowEngine.reject(
                approval_request, request.user, remarks=serializer.validated_data.get("remarks", "")
            )
        except WorkflowEngineError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ApprovalRequestSerializer(approval_request).data)


# --------------------------------------------------------------------------
# Reports
# --------------------------------------------------------------------------

class PendingApprovalsReportView(APIView):
    """GET /reports/pending-approvals/?module=leave"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ApprovalRequest.objects.filter(status=ApprovalStatus.PENDING)
        module = request.query_params.get("module")
        if module:
            qs = qs.filter(module=module)
        data = list(qs.values("module").annotate(pending_count=Count("id")).order_by("module"))
        return Response({"pending_by_module": data, "total_pending": qs.count()})


class NotificationSummaryReportView(APIView):
    """GET /reports/notification-summary/?user_id=  (staff can view any user; others see only their own)"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Notification.objects.all()
        user_id = request.query_params.get("user_id")
        if user_id:
            if not (request.user.is_staff or request.user.is_superuser) and str(request.user.id) != str(user_id):
                return Response({"detail": "Not permitted to view other users' notifications."}, status=status.HTTP_403_FORBIDDEN)
            qs = qs.filter(user_id=user_id)
        elif not (request.user.is_staff or request.user.is_superuser):
            qs = qs.filter(user=request.user)

        data = list(
            qs.values("module").annotate(
                total=Count("id"),
                unread=Count("id", filter=Q(is_read=False)),
            ).order_by("module")
        )
        return Response({"summary": data, "total_notifications": qs.count()})


class ApprovalTurnaroundReportView(APIView):
    """GET /reports/approval-turnaround/?module=leave - avg time from creation to completion."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ApprovalRequest.objects.filter(
            status__in=[ApprovalStatus.APPROVED, ApprovalStatus.REJECTED],
            completed_at__isnull=False,
        )
        module = request.query_params.get("module")
        if module:
            qs = qs.filter(module=module)

        qs = qs.annotate(
            turnaround=ExpressionWrapper(F("completed_at") - F("created_at"), output_field=DurationField())
        )
        avg_turnaround = qs.aggregate(avg=Avg("turnaround"))["avg"]
        avg_hours = avg_turnaround.total_seconds() / 3600 if avg_turnaround else None

        return Response({
            "completed_requests": qs.count(),
            "average_turnaround_hours": round(avg_hours, 2) if avg_hours is not None else None,
        })


# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------

class DashboardView(APIView):
    """GET /dashboard/ - pending approvals for me, today's notifications, workflow status, analytics."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        today = timezone.now().date()

        pending_approvals_for_me = ApprovalRequest.objects.filter(
            status=ApprovalStatus.PENDING
        ).filter(
            Q(current_step__approver_user=user) | Q(current_step__approver_role__user=user)
        ).distinct().count()

        todays_notifications = Notification.objects.filter(
            user=user, created_at__date=today
        ).count()

        workflow_status = list(ApprovalRequest.objects.values("status").annotate(count=Count("id")))

        approval_analytics = {
            "total_requests": ApprovalRequest.objects.count(),
            "approved": ApprovalRequest.objects.filter(status=ApprovalStatus.APPROVED).count(),
            "rejected": ApprovalRequest.objects.filter(status=ApprovalStatus.REJECTED).count(),
            "pending": ApprovalRequest.objects.filter(status=ApprovalStatus.PENDING).count(),
        }

        return Response({
            "pending_approvals_for_me": pending_approvals_for_me,
            "todays_notifications": todays_notifications,
            "workflow_status": workflow_status,
            "approval_analytics": approval_analytics,
        })
