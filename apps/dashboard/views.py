from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.response import success_response
from core.permissions import IsHR

from apps.employees.models import Employee
from apps.attendance.models import Attendance
from apps.leave.models import LeaveRequest
from apps.payroll.models import Payslip
from apps.recruitment.models import JobApplication
from apps.assets.models import Asset
from apps.projects.models import Project


class DashboardSummaryView(APIView):
    """
    Aggregate analytics for the HR dashboard: headcount, attendance today,
    pending leave requests, open recruitment pipeline, asset status, active projects.
    """
    permission_classes = [IsAuthenticated, IsHR]

    def get(self, request):
        today = timezone.now().date()
        data = {
            "headcount": {
                "total": Employee.objects.count(),
                "active": Employee.objects.filter(employment_status="ACTIVE").count(),
            },
            "attendance_today": dict(
                Attendance.objects.filter(date=today).values("status").annotate(c=Count("id")).values_list("status", "c")
            ),
            "leave": {
                "pending": LeaveRequest.objects.filter(status="PENDING").count(),
                "approved_this_month": LeaveRequest.objects.filter(
                    status="APPROVED", start_date__month=today.month, start_date__year=today.year
                ).count(),
            },
            "payroll_current_month": {
                "total_net": Payslip.objects.filter(month=today.month, year=today.year).aggregate(t=Sum("net_salary"))["t"] or 0,
                "payslips_generated": Payslip.objects.filter(month=today.month, year=today.year).count(),
            },
            "recruitment_pipeline": dict(
                JobApplication.objects.values("status").annotate(c=Count("id")).values_list("status", "c")
            ),
            "assets": dict(
                Asset.objects.values("status").annotate(c=Count("id")).values_list("status", "c")
            ),
            "projects_active": Project.objects.filter(status="ACTIVE").count(),
        }
        return success_response(data)
