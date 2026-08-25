from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .serializers import AttendanceRecordSerializer
from .queries.attendance_queries import AttendanceQuery
from .services.attendance_service import AttendanceService


class AttendanceViewSet(viewsets.ViewSet):

    @action(detail=False, methods=["post"], url_path="check-in")
    def check_in(self, request):
        record = AttendanceService(actor=request.user).check_in(request.user.employee_profile)
        return Response(AttendanceRecordSerializer(record).data)

    @action(detail=False, methods=["post"], url_path="check-out")
    def check_out(self, request):
        record = AttendanceService(actor=request.user).check_out(request.user.employee_profile)
        return Response(AttendanceRecordSerializer(record).data)

    @action(detail=False, methods=["get"], url_path="history")
    def history(self, request):
        employee = request.user.employee_profile
        records = AttendanceQuery.for_employee_in_range(
            employee.id, request.query_params["start"], request.query_params["end"]
        )
        return Response(AttendanceRecordSerializer(records, many=True).data)
