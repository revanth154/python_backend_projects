from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsHR
from apps.employees.models import Employee
from apps.attendance.models import Attendance
from apps.payroll.models import Payslip
from .services import build_csv_response, build_excel_response, build_pdf_response

EMPLOYEE_HEADERS = ["Employee Code", "Name", "Department", "Designation", "Status"]
ATTENDANCE_HEADERS = ["Employee Code", "Date", "Status", "Check In", "Check Out"]
PAYROLL_HEADERS = ["Employee Code", "Month", "Year", "Basic", "Allowances", "Deductions", "Net Salary"]


def _employee_rows():
    return [
        [e.employee_code, e.user.get_full_name() or e.user.username,
         e.department.name if e.department else "-", e.designation, e.employment_status]
        for e in Employee.objects.select_related("user", "department").all()
    ]


def _attendance_rows():
    return [
        [a.employee.employee_code, a.date, a.status, a.check_in, a.check_out]
        for a in Attendance.objects.select_related("employee").all()
    ]


def _payroll_rows():
    return [
        [p.employee.employee_code, p.month, p.year, p.basic_salary, p.allowances, p.deductions, p.net_salary]
        for p in Payslip.objects.select_related("employee").all()
    ]


class BaseReportView(APIView):
    permission_classes = [IsAuthenticated, IsHR]
    headers = []
    rows_fn = None
    title = "Report"
    base_filename = "report"

    def get(self, request, fmt):
        rows = self.rows_fn()
        if fmt == "csv":
            return build_csv_response(f"{self.base_filename}.csv", self.headers, rows)
        if fmt == "excel":
            return build_excel_response(f"{self.base_filename}.xlsx", self.headers, rows, self.title)
        if fmt == "pdf":
            return build_pdf_response(f"{self.base_filename}.pdf", self.title, self.headers, rows)
        from core.response import error_response
        return error_response("Unsupported format. Use csv, excel, or pdf.", status_code=400)


class EmployeeReportView(BaseReportView):
    headers = EMPLOYEE_HEADERS
    rows_fn = staticmethod(_employee_rows)
    title = "Employee Report"
    base_filename = "employee_report"


class AttendanceReportView(BaseReportView):
    headers = ATTENDANCE_HEADERS
    rows_fn = staticmethod(_attendance_rows)
    title = "Attendance Report"
    base_filename = "attendance_report"


class PayrollReportView(BaseReportView):
    headers = PAYROLL_HEADERS
    rows_fn = staticmethod(_payroll_rows)
    title = "Payroll Report"
    base_filename = "payroll_report"
