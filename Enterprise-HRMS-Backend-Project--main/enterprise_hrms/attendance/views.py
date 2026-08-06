from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend

from api.permissions import IsManager
from api.responses import success_response
from audit_logs.utils import log_action
from .models import Attendance
from .serializers import AttendanceSerializer


class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related('employee').all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsManager]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['employee', 'status', 'date']
    search_fields = ['employee__employee_id', 'employee__first_name', 'employee__last_name']
    ordering_fields = ['date', 'created_at']

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'ATTENDANCE_MARKED', f"Attendance marked for {instance.employee.employee_id} on {instance.date}")

    @action(detail=False, methods=['post'], url_path='mark')
    def mark_attendance(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        log_action(request.user, 'ATTENDANCE_MARKED', f"Attendance marked for {instance.employee.employee_id}")
        return success_response(serializer.data, "Attendance marked successfully", status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='monthly')
    def monthly_attendance(self, request):
        employee_id = request.query_params.get('employee')
        month = request.query_params.get('month')
        year = request.query_params.get('year')
        qs = self.get_queryset()
        if employee_id:
            qs = qs.filter(employee_id=employee_id)
        if month:
            qs = qs.filter(date__month=month)
        if year:
            qs = qs.filter(date__year=year)
        serializer = self.get_serializer(qs, many=True)
        return success_response(serializer.data)

    @action(detail=False, methods=['get'], url_path='report')
    def attendance_report(self, request):
        qs = self.get_queryset()
        summary = {}
        for record in qs:
            emp = record.employee.employee_id
            summary.setdefault(emp, {'present': 0, 'absent': 0, 'half_day': 0, 'late': 0, 'on_leave': 0})
            summary[emp][record.status] = summary[emp].get(record.status, 0) + 1
        return success_response(summary)
