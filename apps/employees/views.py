from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Employee
from .serializers import EmployeeSerializer


class EmployeeViewSet(StandardModelViewSet):
    """
    CRUD API for Employee.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['department', 'employment_status']
    """
    queryset = Employee.objects.all().select_related()
    serializer_class = EmployeeSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['department', 'employment_status']
    search_fields = ['employee_code', 'user__first_name', 'user__last_name', 'designation']
    ordering_fields = ['date_of_joining', 'employee_code']
    ordering = ['date_of_joining', 'employee_code']
