"""Overtime calculation — previously duplicated between the check-out view
and a nightly reconciliation script, with the script rounding differently
(floor vs round), causing payroll discrepancies flagged by finance."""
STANDARD_WORKDAY_MINUTES = 8 * 60


def compute_overtime_minutes(check_in, check_out) -> int:
    worked_minutes = int((check_out - check_in).total_seconds() // 60)
    return max(0, worked_minutes - STANDARD_WORKDAY_MINUTES)
