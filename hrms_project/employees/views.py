import logging

from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .models import Department, Employee
from .permissions import IsAdminOrHRForWrite, IsOwnerOrElevated
from .serializers import DepartmentSerializer, EmployeeSerializer
from .services import send_welcome_email

logger = logging.getLogger("hrms")


class StandardResultsPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrHRForWrite]


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdminOrHRForWrite, IsOwnerOrElevated]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["first_name", "last_name", "email", "employee_id"]
    ordering_fields = ["employee_id", "salary", "joining_date"]

    def get_queryset(self):
        qs = Employee.objects.select_related("department", "user").all()
        user = self.request.user
        department = self.request.query_params.get("department")
        if department:
            qs = qs.filter(department__name=department)
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() == "true")
        # Plain employees only ever see their own record in *list* results.
        # For detail actions (retrieve/update/delete) we deliberately keep
        # the full queryset so IsOwnerOrElevated can return a proper 403
        # (permission denied) instead of a misleading 404.
        if self.action == "list" and user.is_authenticated and not (user.is_admin_role or user.is_hr_role):
            qs = qs.filter(user=user)
        return qs

    def perform_create(self, serializer):
        employee = serializer.save()
        try:
            send_welcome_email(employee)
        except Exception:  # pragma: no cover - defensive; email failures shouldn't break create
            logger.exception("Failed to send welcome email for %s", employee.employee_id)

    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):
        try:
            employee = Employee.objects.get(user=request.user)
        except Employee.DoesNotExist:
            return Response({"detail": "no employee profile"}, status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(employee).data)
