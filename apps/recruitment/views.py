from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import JobApplication
from .serializers import JobApplicationSerializer


class JobApplicationViewSet(StandardModelViewSet):
    """
    CRUD API for JobApplication.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['status', 'department']
    """
    queryset = JobApplication.objects.all().select_related()
    serializer_class = JobApplicationSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['status', 'department']
    search_fields = ['candidate_name', 'candidate_email', 'job_title']
    ordering_fields = ['applied_on']
    ordering = ['applied_on']
