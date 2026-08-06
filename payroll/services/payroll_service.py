from decimal import Decimal

from django.db import transaction
from django.db.models import Sum, Count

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
    """
    Payroll Business Service
    """

    # ============================================================
    # Payroll CRUD
    # ============================================================

    @staticmethod
    @transaction.atomic
    def create_payroll(serializer):
        """
        Create payroll and calculate net salary.
        """

        data = serializer.validated_data

        basic = data["basic_salary"]
        allowances = data.get("allowances", Decimal("0.00"))
        deductions = data.get("deductions", Decimal("0.00"))

        net_salary = basic + allowances - deductions

        payroll = serializer.save(
            net_salary=net_salary
        )

        return payroll

    @staticmethod
    @transaction.atomic
    def update_payroll(serializer):
        """
        Update payroll and recalculate salary.
        """

        data = serializer.validated_data

        basic = data["basic_salary"]
        allowances = data.get("allowances", Decimal("0.00"))
        deductions = data.get("deductions", Decimal("0.00"))

        net_salary = basic + allowances - deductions

        payroll = serializer.save(
            net_salary=net_salary
        )

        return payroll

    @staticmethod
    @transaction.atomic
    def delete_payroll(payroll):
        """
        Delete payroll.
        """

        payroll.delete()

    @staticmethod
    def payroll_summary():
        """
        Payroll dashboard summary.
        """

        return Payroll.objects.aggregate(
            total_salary=Sum("net_salary"),
            total_records=Count("id"),
        )

    # ============================================================
    # Payroll Run
    # ============================================================

    @staticmethod
    @transaction.atomic
    def create_payroll_run(payroll_run):

        payroll_run.status = PayrollRun.PROCESSING
        payroll_run.save()

        return payroll_run

    # ============================================================
    # Payslip Generation
    # ============================================================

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
            fixed_deductions +
            lwp_deduction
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

        PayslipPDFGenerator.generate(
            payslip
        )

        return payslip

    # ============================================================
    # Approval
    # ============================================================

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