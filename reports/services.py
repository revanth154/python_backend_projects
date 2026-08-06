from employees.models import Employee
from departments.models import Department
from attendance.models import Attendance
from payroll.models import Payroll


class ReportService:

    @staticmethod
    def employee_report():
        return Employee.objects.select_related(
            "department"
        ).all()

    @staticmethod
    def department_report():
        return Department.objects.all()

    @staticmethod
    def attendance_report():
        return Attendance.objects.select_related(
            "employee"
        ).all()

    @staticmethod
    def payroll_report():
        return Payroll.objects.select_related(
            "employee"
        ).all()