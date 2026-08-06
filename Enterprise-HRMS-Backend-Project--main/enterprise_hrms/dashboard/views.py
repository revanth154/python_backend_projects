from datetime import date
from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from api.responses import success_response
from employees.models import Employee
from departments.models import Department
from attendance.models import Attendance
from leave_management.models import LeaveRequest
from payroll.models import Payroll
from employees.serializers import EmployeeSerializer


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = date.today()

        total_employees = Employee.objects.count()
        total_departments = Department.objects.count()
        attendance_today = Attendance.objects.filter(date=today, status='present').count()
        pending_leaves = LeaveRequest.objects.filter(
            status__in=[LeaveRequest.Status.PENDING, LeaveRequest.Status.MANAGER_APPROVED]
        ).count()
        payroll_this_month = Payroll.objects.filter(
            month=today.month, year=today.year
        ).aggregate(total=Sum('net_salary'))['total'] or 0
        recent_employees = Employee.objects.order_by('-created_at')[:5]

        return success_response({
            'total_employees': total_employees,
            'departments': total_departments,
            'attendance_today': attendance_today,
            'pending_leaves': pending_leaves,
            'payroll_this_month': payroll_this_month,
            'recent_employees': EmployeeSerializer(recent_employees, many=True).data,
        })
