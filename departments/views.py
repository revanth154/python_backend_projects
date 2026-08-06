from django.db.models import Count
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend

from api.pagination import StandardResultsSetPagination

from .models import Department
from .permissions import DepartmentPermission
from .serializers import DepartmentSerializer
from .services import DepartmentService


class DepartmentViewSet(viewsets.ModelViewSet):
    """
    Enterprise Department CRUD API
    """

    queryset = Department.objects.annotate(
        employee_count=Count("employees")
    )

    serializer_class = DepartmentSerializer
    permission_classes = [DepartmentPermission]
    pagination_class = StandardResultsSetPagination

    filter_backends = [
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    ]

    search_fields = [
        "name",
        "code",
        "manager",
    ]

    filterset_fields = [
        "name",
        "code",
    ]

    ordering_fields = [
        "name",
        "created_at",
    ]

    ordering = [
        "name",
    ]

    def perform_create(self, serializer):
        DepartmentService.create_department(serializer)

    def perform_update(self, serializer):
        DepartmentService.update_department(serializer)

    def perform_destroy(self, instance):
        DepartmentService.delete_department(instance)

    @action(detail=False, methods=["get"])
    def statistics(self, request):
        queryset = DepartmentService.get_department_statistics()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)