"""
Module 4: Business Rules

Standalone validator functions used by the service layer. Kept separate from
models/services so they can be unit tested in isolation and reused anywhere.
"""
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_dates(start_date, end_date):
    """End date must be >= start date."""
    if end_date < start_date:
        raise ValidationError('End date must be greater than or equal to start date.')


def validate_not_in_past(start_date, is_hr_override=False):
    """Leave cannot start in the past, unless HR overrides."""
    if is_hr_override:
        return
    if start_date < timezone.localdate():
        raise ValidationError('Leave cannot start in the past.')


def validate_no_overlap(employee, start_date, end_date, queryset, exclude_id=None):
    """Employee cannot apply for overlapping leave (active requests only)."""
    active_statuses = ['PENDING', 'MANAGER_APPROVED', 'APPROVED']
    overlapping = queryset.filter(
        employee=employee,
        status__in=active_statuses,
        start_date__lte=end_date,
        end_date__gte=start_date,
    )
    if exclude_id:
        overlapping = overlapping.exclude(id=exclude_id)
    if overlapping.exists():
        raise ValidationError('Leave request overlaps with an existing leave request.')


def validate_sufficient_balance(balance, requested_days):
    """Leave balance must be available and cannot exceed annual allocation."""
    if balance is None:
        raise ValidationError('No leave balance record found for this leave type/year.')
    if requested_days > balance.remaining_days:
        raise ValidationError(
            f'Insufficient leave balance. Remaining: {balance.remaining_days}, Requested: {requested_days}'
        )


def calculate_working_days(start_date, end_date, holidays=None):
    """
    Calculate total leave days between start_date and end_date (inclusive),
    honoring company policy on weekends/holidays (Module 4 + settings.LEAVE_POLICY).
    """
    policy = getattr(settings, 'LEAVE_POLICY', {})
    count_weekends = policy.get('COUNT_WEEKENDS_AS_LEAVE', False)
    count_holidays = policy.get('COUNT_HOLIDAYS_AS_LEAVE', False)
    weekend_days = set(policy.get('WEEKEND_DAYS', [5, 6]))
    holidays = holidays or set()

    total = 0
    current = start_date
    while current <= end_date:
        is_weekend = current.weekday() in weekend_days
        is_holiday = current in holidays
        if is_weekend and not count_weekends:
            current += timedelta(days=1)
            continue
        if is_holiday and not count_holidays:
            current += timedelta(days=1)
            continue
        total += 1
        current += timedelta(days=1)
    return total


def validate_no_edit_if_approved(leave_request):
    """Approved leave cannot be edited."""
    if leave_request.status == 'APPROVED':
        raise ValidationError('Approved leave cannot be edited.')
