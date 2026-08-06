from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Sum

from attendance.models import Attendance
from leave_management.models import LeaveRequest, LeaveStatus

from payroll.calculations import PayrollCalculator
from payroll.models import (
    Payroll,
    PayrollRun,
    Payslip,
    SalaryStructure,
)
from payroll.pdf_generator import PayslipPDFGenerator


class PayrollService:

    # ==========================================================
    # OLD PAYROLL CRUD METHODS (Required for existing tests)
    # ==========================================================

    @staticmethod
    @transaction.atomic
    def create_payroll(serializer):

        payroll = serializer.save(commit=False) if hasattr(serializer, "save") else serializer.save()

        payroll.net_salary = (
            payroll.basic_salary
            + payroll.allowances
            - payroll.deductions
        )

        payroll.save()

        return payroll

    @staticmethod
    @transaction.atomic
    def update_payroll(serializer):

        payroll = serializer.save()

        payroll.net_salary = (
            payroll.basic_salary
            + payroll.allowances
            - payroll.deductions
        )

        payroll.save(update_fields=["net_salary"])

        return payroll

    @staticmethod
    @transaction.atomic
    def delete_payroll(payroll):

        payroll.delete()

    @staticmethod
    def payroll_summary():

        return Payroll.objects.aggregate(
            total_salary=Sum("net_salary")
        )

    # ==========================================================
    # NEW PAYROLL RUN METHODS
    # ==========================================================

    @staticmethod
    @transaction.atomic
    def create_payroll_run(payroll_run):

        payroll_run.status = PayrollRun.PROCESSING
        payroll_run.save()

        return payroll_run

    @staticmethod
    @transaction.atomic
    def generate_payslip(employee, payroll_run):

        salary_structure = SalaryStructure.objects.get(
            employee=employee,
            status=SalaryStructure.ACTIVE,
        )

        gross_salary = PayrollCalculator.gross_salary(
            salary_structure
        )

        fixed_deductions = PayrollCalculator.fixed_deductions(
            salary_structure
        )

        working_days = 30

        present_days = Attendance.objects.filter(
            employee=employee,
            date__month=payroll_run.payroll_month,
            date__year=payroll_run.payroll_year,
            status=Attendance.AttendanceStatus.PRESENT,
        ).count()

        approved_leave_days = LeaveRequest.objects.filter(
            employee=employee,
            status=LeaveStatus.APPROVED,
            start_date__month=payroll_run.payroll_month,
            start_date__year=payroll_run.payroll_year,
        ).count()

        leave_without_pay = max(
            working_days - (
                present_days + approved_leave_days
            ),
            0,
        )

        lwp_deduction = PayrollCalculator.lwp_deduction(
            gross_salary,
            working_days,
            leave_without_pay,
        )

        total_deductions = (
            fixed_deductions + lwp_deduction
        )

        net_salary = PayrollCalculator.net_salary(
            gross_salary,
            total_deductions,
        )

        payslip = Payslip.objects.create(
            employee=employee,
            payroll_run=payroll_run,
            gross_salary=gross_salary,
            total_deductions=total_deductions,
            net_salary=net_salary,
            working_days=working_days,
            present_days=present_days,
            leave_days=approved_leave_days,
            overtime_hours=Decimal("0.00"),
        )

        PayslipPDFGenerator.generate(payslip)

        return payslip

    @staticmethod
    @transaction.atomic
    def approve_payroll(payroll_run, approver):

        payroll_run.status = PayrollRun.APPROVED
        payroll_run.approved_by = approver
        payroll_run.save()

        return payroll_run

    @staticmethod
    @transaction.atomic
    def release_payroll(payroll_run):

        if payroll_run.status != PayrollRun.APPROVED:
            raise ValueError(
                "Payroll must be approved before release."
            )

        payroll_run.status = PayrollRun.RELEASED
        payroll_run.save()

        return payroll_run

    @staticmethod
    def payroll_dashboard_summary():

        return Payslip.objects.aggregate(
            total_employees=Count("id"),
            total_gross=Sum("gross_salary"),
            total_deductions=Sum("total_deductions"),
            total_net=Sum("net_salary"),
        )