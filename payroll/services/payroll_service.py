"""
PayrollService — the biggest consolidation win of this refactor. BEFORE,
"run payroll" logic existed as a 300-line function inside
`payroll/views.py::RunPayrollView.post()`, mixing: querying employees,
querying attendance, computing overtime, computing deductions, writing
Payslip rows, and building the HTTP response, all in one method — untestable
without a full request/response cycle and a live database.

AFTER: PayrollService.run_payroll_for_period() is a plain method, unit-tested
directly, that composes AttendanceQuery + payroll utils and writes results
via the query/model layer. The view is now ~10 lines.
"""
from django.db import transaction

from common.services.base import BaseService
from common.exceptions import BusinessRuleViolation
from common.utils.money import to_currency
from common.utils.dates import working_days_between
from employee.queries.employee_queries import EmployeeQuery
from attendance.queries.attendance_queries import AttendanceQuery
from payroll.models import PayrollProfile, PayrollRun, Payslip
from payroll.validators.payroll_validators import PayrollValidator
from payroll.utils.overtime_rate import compute_overtime_pay


class PayrollService(BaseService):

    def initialize_payroll_profile(self, employee):
        PayrollProfile.objects.get_or_create(employee=employee)

    def run_payroll_for_period(self, period_start, period_end, department_id=None) -> PayrollRun:
        PayrollValidator.validate_period_not_already_run(period_start, period_end)

        employees = EmployeeQuery.active_in_department(department_id) if department_id else EmployeeQuery.base_queryset().filter(status="active")
        total_working_days = working_days_between(period_start, period_end)
        if total_working_days == 0:
            raise BusinessRuleViolation("Payroll period contains no working days.")

        with self.atomic_operation():
            payroll_run = PayrollRun.objects.create(period_start=period_start, period_end=period_end)

            payslips = []
            for employee in employees:
                payslips.append(self._build_payslip(employee, payroll_run, period_start, period_end, total_working_days))
            Payslip.objects.bulk_create(payslips)

        return payroll_run

    def _build_payslip(self, employee, payroll_run, period_start, period_end, total_working_days) -> Payslip:
        attendance_counts = AttendanceQuery.monthly_summary_counts(employee.id, period_start, period_end)
        absent_days = attendance_counts.get("absent", 0)
        present_days = max(total_working_days - absent_days, 0)

        gross_pay = to_currency(employee.base_salary * present_days / total_working_days)
        deductions = to_currency(employee.base_salary * absent_days / total_working_days)

        overtime_minutes = sum(
            r.overtime_minutes for r in AttendanceQuery.for_employee_in_range(employee.id, period_start, period_end)
        )
        overtime_pay = compute_overtime_pay(employee.base_salary, overtime_minutes)

        net_pay = to_currency(gross_pay - deductions + overtime_pay)

        return Payslip(
            payroll_run=payroll_run, employee=employee,
            gross_pay=gross_pay, deductions=deductions,
            overtime_pay=overtime_pay, net_pay=net_pay,
        )

    def finalize_run(self, payroll_run: PayrollRun) -> PayrollRun:
        PayrollValidator.validate_run_is_draft(payroll_run)
        payroll_run.status = PayrollRun.Status.FINALIZED
        payroll_run.save(update_fields=["status"])
        return payroll_run
