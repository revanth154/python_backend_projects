from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import EmployeeDocument
from .serializers import EmployeeDocumentSerializer


class EmployeeDocumentViewSet(StandardModelViewSet):
    """
    CRUD API for EmployeeDocument.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['document_type', 'employee']
    """
    queryset = EmployeeDocument.objects.all().select_related()
    serializer_class = EmployeeDocumentSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['document_type', 'employee']
    search_fields = ['employee__employee_code', 'document_type']
    ordering_fields = ['uploaded_on']
    ordering = ['uploaded_on']
