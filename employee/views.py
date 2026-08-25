"""
Employee views — thin by design: parse/validate input via serializer,
delegate to service, serialize output. No business logic, no direct ORM
writes, no email/notification calls.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Employee
from .serializers import EmployeeReadSerializer, EmployeeCreateSerializer
from .queries.employee_queries import EmployeeQuery
from .services.employee_service import EmployeeService


class EmployeeViewSet(viewsets.ViewSet):

    def list(self, request):
        employees = EmployeeQuery.search(
            department_id=request.query_params.get("department"),
            status=request.query_params.get("status"),
            query=request.query_params.get("q"),
        )
        return Response(EmployeeReadSerializer(employees, many=True).data)

    def retrieve(self, request, pk=None):
        employee = EmployeeQuery.get_by_id(pk)
        return Response(EmployeeReadSerializer(employee).data)

    def create(self, request):
        serializer = EmployeeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        employee = EmployeeService(actor=request.user).onboard_employee(**serializer.validated_data)
        return Response(EmployeeReadSerializer(employee).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="change-status")
    def change_status(self, request, pk=None):
        employee = EmployeeQuery.get_by_id(pk)
        updated = EmployeeService(actor=request.user).change_status(employee, request.data.get("status"))
        return Response(EmployeeReadSerializer(updated).data)
