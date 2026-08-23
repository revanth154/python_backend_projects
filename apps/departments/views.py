from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Department
from .serializers import DepartmentSerializer


class DepartmentViewSet(StandardModelViewSet):
    """
    CRUD API for Department.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: []
    """
    queryset = Department.objects.all().select_related()
    serializer_class = DepartmentSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = []
    search_fields = ['name', 'code']
    ordering_fields = ['name']
    ordering = ['name']
