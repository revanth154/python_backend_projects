from datetime import date

from employees.models import Employee
from departments.models import Department
from attendance.models import Attendance
from leave_management.models import LeaveRequest
from payroll.models import Payroll


class DashboardService:

    @staticmethod
    def dashboard_data():

        today = date.today()

        return {

            "total_employees":
                Employee.objects.count(),

            "total_departments":
                Department.objects.count(),

            "attendance_today":
                Attendance.objects.filter(
                    date=today
                ).count(),

            "pending_leaves":
                LeaveRequest.objects.filter(
                    status="PENDING"
                ).count(),

            "payroll_this_month":
                Payroll.objects.filter(
                    month=today.month,
                    year=today.year,
                ).count(),

            "recent_employees":
                list(
                    Employee.objects.order_by(
                        "-created_at"
                    ).values(
                        "employee_id",
                        "first_name",
                        "last_name",
                    )[:5]
                ),
        }