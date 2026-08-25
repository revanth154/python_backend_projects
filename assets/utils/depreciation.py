"""Straight-line depreciation — previously calculated inline inside a
Django admin action (`admin.py`), invisible to and untestable from the API."""
from datetime import date
from decimal import Decimal
from common.utils.money import to_currency


def current_book_value(purchase_value: Decimal, purchase_date: date, useful_life_years: int, as_of: date = None) -> Decimal:
    as_of = as_of or date.today()
    if useful_life_years <= 0:
        return to_currency(purchase_value)
    years_elapsed = Decimal((as_of - purchase_date).days) / Decimal("365.25")
    depreciation_per_year = Decimal(purchase_value) / Decimal(useful_life_years)
    depreciated = depreciation_per_year * min(years_elapsed, Decimal(useful_life_years))
    return to_currency(max(Decimal(purchase_value) - depreciated, Decimal("0")))
