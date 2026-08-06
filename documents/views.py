from django_filters.rest_framework import DjangoFilterBackend

from rest_framework import viewsets
from rest_framework.filters import SearchFilter, OrderingFilter

from api.pagination import StandardResultsSetPagination

from .models import Document
from .permissions import DocumentPermission
from .serializers import DocumentSerializer
from .services import DocumentService


class DocumentViewSet(viewsets.ModelViewSet):

    queryset = Document.objects.select_related(
        "employee"
    )

    serializer_class = DocumentSerializer
    permission_classes = [DocumentPermission]
    pagination_class = StandardResultsSetPagination

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = [
        "document_type",
        "employee",
    ]

    search_fields = [
        "employee__employee_id",
        "employee__first_name",
    ]

    ordering_fields = [
        "uploaded_at",
    ]

    ordering = [
        "-uploaded_at",
    ]

    def perform_create(self, serializer):
        DocumentService.upload_document(serializer)

    def perform_update(self, serializer):
        DocumentService.update_document(serializer)

    def perform_destroy(self, instance):
        DocumentService.delete_document(instance)