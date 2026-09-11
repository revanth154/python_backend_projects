import csv
import logging

from django.db.models import Avg, Count
from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from employees.models import Department, Employee
from employees.permissions import IsAdminOrHR

logger = logging.getLogger("hrms")


class DashboardView(APIView):
    """GET /api/v1/reports/dashboard/ - aggregate HR stats."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = {
            "total_employees": Employee.objects.count(),
            "active_employees": Employee.objects.active().count(),
            "total_departments": Department.objects.count(),
            "average_salary": Employee.objects.aggregate(avg=Avg("salary"))["avg"] or 0,
            "employees_per_department": list(
                Department.objects.annotate(count=Count("employees")).values("name", "count")
            ),
        }
        return Response(data)


class EmployeeExportView(APIView):
    """GET /api/v1/reports/employees/export/ - CSV export, Admin/HR only."""
    permission_classes = [IsAdminOrHR]

    def get(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="employees.csv"'
        writer = csv.writer(response)
        writer.writerow(["employee_id", "first_name", "last_name", "email", "department", "salary"])
        for emp in Employee.objects.select_related("department").all():
            writer.writerow([emp.employee_id, emp.first_name, emp.last_name, emp.email, emp.department.name, emp.salary])
        return response
