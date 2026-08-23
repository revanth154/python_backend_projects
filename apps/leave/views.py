from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import LeaveRequest
from .serializers import LeaveRequestSerializer


class LeaveRequestViewSet(StandardModelViewSet):
    """
    CRUD API for LeaveRequest.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['status', 'leave_type', 'employee']
    """
    queryset = LeaveRequest.objects.all().select_related()
    serializer_class = LeaveRequestSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['status', 'leave_type', 'employee']
    search_fields = ['employee__employee_code', 'leave_type']
    ordering_fields = ['start_date']
    ordering = ['start_date']
