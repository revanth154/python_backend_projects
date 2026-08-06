from rest_framework import viewsets
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from api.pagination import StandardResultsSetPagination
from api.permissions import IsAdminOrHR
from .models import Employee
from .serializers import EmployeeSerializer
from .permissions import EmployeePermission
from .services import EmployeeService


class EmployeeViewSet(viewsets.ModelViewSet):
    """
    Enterprise Employee CRUD API
    """

    queryset = Employee.objects.select_related(
        "department"
    ).order_by("employee_id")

    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminOrHR,]
    pagination_class = StandardResultsSetPagination

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    filterset_fields = [
        "department",
        "gender",
        "status",
        "designation",
    ]

    search_fields = [
        "employee_id",
        "first_name",
        "last_name",
        "email",
        "phone",
    ]

    ordering_fields = [
        "employee_id",
        "salary",
        "joining_date",
        "created_at",
    ]

    ordering = [
        "employee_id",
    ]

    def perform_create(self, serializer):
        EmployeeService.create_employee(serializer)

    def perform_update(self, serializer):
        EmployeeService.update_employee(serializer)
def perform_destroy(self, instance):
    EmployeeService.delete_employee(
        instance,
        self.request,
    )