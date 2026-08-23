from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Project
from .serializers import ProjectSerializer


class ProjectViewSet(StandardModelViewSet):
    """
    CRUD API for Project.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['status', 'department', 'manager']
    """
    queryset = Project.objects.all().select_related()
    serializer_class = ProjectSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['status', 'department', 'manager']
    search_fields = ['name']
    ordering_fields = ['start_date']
    ordering = ['start_date']
