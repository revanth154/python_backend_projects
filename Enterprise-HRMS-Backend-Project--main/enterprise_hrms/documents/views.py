from django.http import FileResponse
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend

from api.permissions import IsOwnerOrAdminHR
from api.responses import success_response, error_response
from audit_logs.utils import log_action
from .models import Document
from .serializers import DocumentSerializer


class DocumentViewSet(viewsets.ModelViewSet):
    """
    Upload / download / delete / list employee documents (resume, aadhaar, PAN, certificates).
    """
    queryset = Document.objects.select_related('employee').all()
    serializer_class = DocumentSerializer
    permission_classes = [IsOwnerOrAdminHR]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['employee', 'document_type']
    search_fields = ['employee__employee_id', 'original_filename']
    ordering_fields = ['uploaded_at']

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'DOCUMENT_UPLOADED', f"Document {instance.document_type} uploaded for {instance.employee.employee_id}")

    def perform_destroy(self, instance):
        log_action(self.request.user, 'DOCUMENT_DELETED', f"Document {instance.document_type} deleted for {instance.employee.employee_id}")
        instance.file.delete(save=False)
        instance.delete()

    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        document = self.get_object()
        if not document.file:
            return error_response("File not found.", status_code=status.HTTP_404_NOT_FOUND)
        return FileResponse(document.file.open('rb'), as_attachment=True, filename=document.original_filename or document.file.name)
