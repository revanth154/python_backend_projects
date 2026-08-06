from datetime import datetime
from decimal import Decimal

from leave_management.models import LeaveBalance, LeaveType


class BalanceService:

    @staticmethod
    def initialize_balance(employee):

        year = datetime.now().year

        for leave_type in LeaveType.objects.all():

            LeaveBalance.objects.get_or_create(
                employee=employee,
                leave_type=leave_type,
                year=year,
                defaults={
                    "allocated_days": leave_type.annual_quota,
                    "used_days": Decimal("0.0"),
                    "remaining_days": Decimal(leave_type.annual_quota),
                },
            )

    @staticmethod
    def deduct_balance(balance, days):

        balance.used_days += days
        balance.remaining_days -= days
        balance.save()

    @staticmethod
    def restore_balance(balance, days):

        balance.used_days -= days
        balance.remaining_days += days
        balance.save()