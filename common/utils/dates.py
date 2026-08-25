"""Date/time helpers reused across Leave, Attendance, and Payroll —
previously duplicated (with subtly different bugs) in all three apps."""
from datetime import date, timedelta
from django.utils import timezone

WEEKEND_DAYS = {5, 6}  # Saturday, Sunday


def is_weekend(d: date) -> bool:
    return d.weekday() in WEEKEND_DAYS


def date_range(start: date, end: date):
    """Inclusive iterator over each date from start to end."""
    if start > end:
        raise ValueError("start date must be on or before end date")
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def working_days_between(start: date, end: date, holidays: set[date] = None) -> int:
    """Counts weekdays between two dates, excluding a supplied holiday set.
    Used by Leave (day-count for a request) and Payroll (pro-rated pay)."""
    holidays = holidays or set()
    return sum(
        1 for d in date_range(start, end)
        if not is_weekend(d) and d not in holidays
    )


def current_month_bounds(reference: date = None) -> tuple[date, date]:
    reference = reference or timezone.now().date()
    start = reference.replace(day=1)
    if start.month == 12:
        next_month = start.replace(year=start.year + 1, month=1)
    else:
        next_month = start.replace(month=start.month + 1)
    end = next_month - timedelta(days=1)
    return start, end
