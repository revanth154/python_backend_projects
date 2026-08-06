from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from api.permissions import IsHR
from employees.models import Employee
from departments.models import Department
from attendance.models import Attendance
from payroll.models import Payroll
from .utils import export_response


class EmployeeReportView(APIView):
    permission_classes = [IsHR]

    def get(self, request):
        fmt = request.query_params.get('export', 'csv')
        qs = Employee.objects.select_related('department').all()
        department = request.query_params.get('department')
        status_filter = request.query_params.get('status')
        if department:
            qs = qs.filter(department_id=department)
        if status_filter:
            qs = qs.filter(status=status_filter)

        headers = ['Employee ID', 'Name', 'Email', 'Phone', 'Department', 'Designation', 'Salary', 'Joining Date', 'Status']
        rows = [
            [e.employee_id, e.full_name, e.email, e.phone,
             e.department.name if e.department else '-', e.designation,
             e.salary, e.joining_date, e.status]
            for e in qs
        ]
        return export_response(fmt, "Employee Report", headers, rows, "employee_report")


class DepartmentReportView(APIView):
    permission_classes = [IsHR]

    def get(self, request):
        fmt = request.query_params.get('export', 'csv')
        qs = Department.objects.all()
        headers = ['Department', 'Code', 'Manager', 'Employee Count']
        rows = [
            [d.name, d.code, d.manager.full_name if d.manager else '-', d.employees.count()]
            for d in qs
        ]
        return export_response(fmt, "Department Report", headers, rows, "department_report")


class AttendanceReportView(APIView):
    permission_classes = [IsHR]

    def get(self, request):
        fmt = request.query_params.get('export', 'csv')
        qs = Attendance.objects.select_related('employee').all()
        month = request.query_params.get('month')
        year = request.query_params.get('year')
        employee_id = request.query_params.get('employee')
        if month:
            qs = qs.filter(date__month=month)
        if year:
            qs = qs.filter(date__year=year)
        if employee_id:
            qs = qs.filter(employee_id=employee_id)

        headers = ['Employee ID', 'Name', 'Date', 'Check In', 'Check Out', 'Status']
        rows = [
            [a.employee.employee_id, a.employee.full_name, a.date, a.check_in or '-', a.check_out or '-', a.status]
            for a in qs
        ]
        return export_response(fmt, "Attendance Report", headers, rows, "attendance_report")


class PayrollReportView(APIView):
    permission_classes = [IsHR]

    def get(self, request):
        fmt = request.query_params.get('export', 'csv')
        qs = Payroll.objects.select_related('employee').all()
        month = request.query_params.get('month')
        year = request.query_params.get('year')
        if month:
            qs = qs.filter(month=month)
        if year:
            qs = qs.filter(year=year)

        headers = ['Employee ID', 'Name', 'Month', 'Year', 'Basic', 'Allowances', 'Deductions', 'Net Salary', 'Status']
        rows = [
            [p.employee.employee_id, p.employee.full_name, p.month, p.year,
             p.basic_salary, p.allowances, p.deductions, p.net_salary, p.status]
            for p in qs
        ]
        return export_response(fmt, "Payroll Report", headers, rows, "payroll_report")
