"""
Reusable business-logic services shared across modules, so viewsets
stay thin and duplicate logic (e.g. leave-balance math, payroll totals)
lives in one place.
"""
from decimal import Decimal


class PayrollCalculationService:
    @staticmethod
    def calculate_net_salary(basic_salary: Decimal, allowances: Decimal, deductions: Decimal) -> Decimal:
        return (Decimal(basic_salary) + Decimal(allowances)) - Decimal(deductions)


class LeaveBalanceService:
    DEFAULT_ANNUAL_QUOTA = {"CASUAL": 12, "SICK": 10, "EARNED": 15}

    @classmethod
    def get_used_days(cls, employee, leave_type, year):
        from apps.leave.models import LeaveRequest
        qs = LeaveRequest.objects.filter(
            employee=employee, leave_type=leave_type, status="APPROVED", start_date__year=year
        )
        return sum((lr.end_date - lr.start_date).days + 1 for lr in qs)

    @classmethod
    def get_balance(cls, employee, leave_type, year):
        quota = cls.DEFAULT_ANNUAL_QUOTA.get(leave_type, 0)
        return quota - cls.get_used_days(employee, leave_type, year)
