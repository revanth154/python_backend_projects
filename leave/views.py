from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from employee.queries.employee_queries import EmployeeQuery
from .serializers import LeaveRequestReadSerializer, LeaveApplySerializer, LeaveBalanceSerializer
from .queries.leave_queries import LeaveRequestQuery, LeaveBalanceQuery
from .services.leave_service import LeaveService


class LeaveRequestViewSet(viewsets.ViewSet):

    def list(self, request):
        employee = EmployeeQuery.get_by_id(request.query_params.get("employee"))
        requests = LeaveRequestQuery.history_for_employee(employee.id)
        return Response(LeaveRequestReadSerializer(requests, many=True).data)

    def create(self, request):
        employee = request.user.employee_profile
        serializer = LeaveApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        leave_request = LeaveService(actor=request.user).apply_leave(employee=employee, **serializer.validated_data)
        return Response(LeaveRequestReadSerializer(leave_request).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        leave_request = LeaveRequestQuery.get_by_id(pk)
        approver = request.user.employee_profile
        updated = LeaveService(actor=request.user).approve_leave(leave_request, approver)
        return Response(LeaveRequestReadSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        leave_request = LeaveRequestQuery.get_by_id(pk)
        approver = request.user.employee_profile
        updated = LeaveService(actor=request.user).reject_leave(leave_request, approver, request.data.get("reason", ""))
        return Response(LeaveRequestReadSerializer(updated).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        leave_request = LeaveRequestQuery.get_by_id(pk)
        updated = LeaveService(actor=request.user).cancel_leave(leave_request)
        return Response(LeaveRequestReadSerializer(updated).data)

    @action(detail=False, methods=["get"], url_path="balances")
    def balances(self, request):
        employee = request.user.employee_profile
        year = int(request.query_params.get("year", 2026))
        balances = LeaveBalanceQuery.for_employee_and_year(employee.id, year)
        return Response(LeaveBalanceSerializer(balances, many=True).data)
