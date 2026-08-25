"""Shared with Attendance/Payroll via common.utils.dates — this module adds
only the leave-specific holiday-calendar lookup."""
from common.utils.dates import working_days_between


def count_leave_days(start_date, end_date, holiday_dates: set) -> float:
    return working_days_between(start_date, end_date, holidays=holiday_dates)
