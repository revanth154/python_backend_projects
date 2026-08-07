import os
import mimetypes
from rest_framework import viewsets, permissions, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404

from .models import EmployeeDocument
from .serializers import EmployeeDocumentSerializer
from .permissions import EmployeeDocumentPermission
from employees.models import Employee
from api.responses import SuccessResponse, ErrorResponse

class EmployeeDocumentViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeDocumentSerializer
    permission_classes = [permissions.IsAuthenticated, EmployeeDocumentPermission]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return EmployeeDocument.objects.none()
        
        if user.role in ['ADMIN', 'HR']:
            return EmployeeDocument.objects.all().order_by('-uploaded_at')
        
        return EmployeeDocument.objects.filter(employee__employee_id=user.employee_id).order_by('-uploaded_at')

    def perform_create(self, serializer):
        user = self.request.user
        if user.role in ['EMPLOYEE', 'MANAGER']:
            try:
                employee = Employee.objects.get(employee_id=user.employee_id)
                serializer.save(employee=employee)
            except Employee.DoesNotExist:
                raise serializers.ValidationError("No employee profile found for the authenticated user.")
        else:
            serializer.save()

    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        document = self.get_object()
        
        if not document.file:
            raise Http404("Document has no file associated.")
            
        file_path = document.file.path
        if not os.path.exists(file_path):
            return Response({"success": False, "message": "File does not exist on disk."}, status=status.HTTP_404_NOT_FOUND)
        
        # Detect correct MIME type from file extension
        content_type, _ = mimetypes.guess_type(file_path)
        content_type = content_type or 'application/octet-stream'
            
        try:
            response = FileResponse(open(file_path, 'rb'), content_type=content_type)
            filename = os.path.basename(file_path)
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            return Response({"success": False, "message": f"Error downloading file: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
