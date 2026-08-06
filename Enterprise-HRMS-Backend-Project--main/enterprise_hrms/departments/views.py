from django.db.models import Count, Avg, Q
from rest_framework import viewsets, filters
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend

from api.permissions import IsAdminOrHR
from api.responses import success_response
from audit_logs.utils import log_action
from .models import Department
from .serializers import DepartmentSerializer, DepartmentStatsSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrHR]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['manager']
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['name', 'code', 'created_at']

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'DEPARTMENT_CREATED', f"Department {instance.name} created")

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'DEPARTMENT_UPDATED', f"Department {instance.name} updated")

    def perform_destroy(self, instance):
        log_action(self.request.user, 'DEPARTMENT_DELETED', f"Department {instance.name} deleted")
        instance.delete()

    @action(detail=True, methods=['get'], url_path='employee-count')
    def employee_count(self, request, pk=None):
        department = self.get_object()
        count = department.employees.count()
        return success_response({'department': department.name, 'employee_count': count})

    @action(detail=False, methods=['get'], url_path='statistics')
    def statistics(self, request):
        qs = Department.objects.annotate(
            employee_count=Count('employees'),
            active_employee_count=Count('employees', filter=Q(employees__status='active')),
            average_salary=Avg('employees__salary'),
        )
        serializer = DepartmentStatsSerializer(qs, many=True)
        return success_response(serializer.data)
