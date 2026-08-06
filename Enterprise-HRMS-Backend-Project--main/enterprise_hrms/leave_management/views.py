from rest_framework import viewsets, filters, status, permissions
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend

from api.permissions import IsManager, IsOwnerOrAdminHR
from api.responses import success_response, error_response
from audit_logs.utils import log_action
from .models import LeaveRequest
from .serializers import LeaveRequestSerializer, LeaveActionSerializer


class LeaveRequestViewSet(viewsets.ModelViewSet):
    """
    Leave workflow:
    Employee applies -> Manager approval -> HR approval -> Approved/Rejected
    """
    queryset = LeaveRequest.objects.select_related('employee').all()
    serializer_class = LeaveRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['employee', 'status', 'leave_type']
    search_fields = ['employee__employee_id', 'employee__first_name', 'reason']
    ordering_fields = ['created_at', 'start_date']

    def get_permissions(self):
        if self.action in ('manager_approve', 'manager_reject', 'hr_approve', 'hr_reject'):
            return [IsManager()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsOwnerOrAdminHR()]
        return super().get_permissions()

    def perform_create(self, serializer):
        instance = serializer.save(status=LeaveRequest.Status.PENDING)
        log_action(self.request.user, 'LEAVE_APPLIED', f"Leave request created for {instance.employee.employee_id}")

    @action(detail=True, methods=['post'], url_path='manager-approve')
    def manager_approve(self, request, pk=None):
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.PENDING:
            return error_response("Leave must be pending for manager approval.")
        serializer = LeaveActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave.status = LeaveRequest.Status.MANAGER_APPROVED
        leave.manager_remarks = serializer.validated_data.get('remarks', '')
        leave.approved_by_manager = request.user
        leave.save()
        log_action(request.user, 'LEAVE_APPROVAL', f"Manager approved leave #{leave.id}")
        return success_response(LeaveRequestSerializer(leave).data, "Leave approved by manager. Pending HR approval.")

    @action(detail=True, methods=['post'], url_path='manager-reject')
    def manager_reject(self, request, pk=None):
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.PENDING:
            return error_response("Leave must be pending for manager rejection.")
        serializer = LeaveActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave.status = LeaveRequest.Status.REJECTED
        leave.manager_remarks = serializer.validated_data.get('remarks', '')
        leave.approved_by_manager = request.user
        leave.save()
        log_action(request.user, 'LEAVE_APPROVAL', f"Manager rejected leave #{leave.id}")
        return success_response(LeaveRequestSerializer(leave).data, "Leave rejected by manager.")

    @action(detail=True, methods=['post'], url_path='hr-approve')
    def hr_approve(self, request, pk=None):
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.MANAGER_APPROVED:
            return error_response("Leave must be manager-approved before HR approval.")
        serializer = LeaveActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave.status = LeaveRequest.Status.HR_APPROVED
        leave.hr_remarks = serializer.validated_data.get('remarks', '')
        leave.approved_by_hr = request.user
        leave.save()
        log_action(request.user, 'LEAVE_APPROVAL', f"HR approved leave #{leave.id} (final)")
        return success_response(LeaveRequestSerializer(leave).data, "Leave approved by HR. Final approval granted.")

    @action(detail=True, methods=['post'], url_path='hr-reject')
    def hr_reject(self, request, pk=None):
        leave = self.get_object()
        if leave.status != LeaveRequest.Status.MANAGER_APPROVED:
            return error_response("Leave must be manager-approved before HR review.")
        serializer = LeaveActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave.status = LeaveRequest.Status.REJECTED
        leave.hr_remarks = serializer.validated_data.get('remarks', '')
        leave.approved_by_hr = request.user
        leave.save()
        log_action(request.user, 'LEAVE_APPROVAL', f"HR rejected leave #{leave.id}")
        return success_response(LeaveRequestSerializer(leave).data, "Leave rejected by HR.")
