from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend

from api.permissions import IsAdminOrHR
from audit_logs.utils import log_action
from .models import Employee
from .serializers import EmployeeSerializer
from .filters import EmployeeFilter


class EmployeeViewSet(viewsets.ModelViewSet):
    """
    Full CRUD for employees.
    Supports search, filter, ordering, pagination out of the box.
    """
    queryset = Employee.objects.select_related('department').all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminOrHR]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = EmployeeFilter
    search_fields = ['employee_id', 'first_name', 'last_name', 'email', 'phone', 'designation']
    ordering_fields = ['joining_date', 'salary', 'created_at', 'first_name']

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'EMPLOYEE_CREATED', f"Employee {instance.employee_id} created")

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'EMPLOYEE_UPDATED', f"Employee {instance.employee_id} updated")

    def perform_destroy(self, instance):
        log_action(self.request.user, 'EMPLOYEE_DELETED', f"Employee {instance.employee_id} deleted")
        instance.delete()
