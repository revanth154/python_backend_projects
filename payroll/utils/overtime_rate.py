"""Reuses common.utils.money for Decimal-safe arithmetic — previously this
calculation used floats (`hourly_rate * 1.5 * hours`), which produced
sub-cent rounding differences that finance flagged during audit."""
from decimal import Decimal
from common.utils.money import to_currency

OVERTIME_MULTIPLIER = Decimal("1.5")
STANDARD_MONTHLY_HOURS = Decimal("160")


def compute_overtime_pay(base_salary: Decimal, overtime_minutes: int) -> Decimal:
    hourly_rate = Decimal(base_salary) / STANDARD_MONTHLY_HOURS
    overtime_hours = Decimal(overtime_minutes) / Decimal("60")
    return to_currency(hourly_rate * OVERTIME_MULTIPLIER * overtime_hours)
