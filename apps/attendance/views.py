from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Attendance
from .serializers import AttendanceSerializer


class AttendanceViewSet(StandardModelViewSet):
    """
    CRUD API for Attendance.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['status', 'employee', 'date']
    """
    queryset = Attendance.objects.all().select_related()
    serializer_class = AttendanceSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['status', 'employee', 'date']
    search_fields = ['employee__employee_code']
    ordering_fields = ['date']
    ordering = ['date']
