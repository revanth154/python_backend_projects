"""Decimal-safe money helpers — previously payroll code mixed float and
Decimal arithmetic across services, causing rounding drift."""
from decimal import Decimal, ROUND_HALF_UP

TWO_PLACES = Decimal("0.01")


def to_currency(value) -> Decimal:
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def prorate(amount: Decimal, worked_units: int, total_units: int) -> Decimal:
    if total_units <= 0:
        return to_currency(0)
    return to_currency(Decimal(amount) * Decimal(worked_units) / Decimal(total_units))
