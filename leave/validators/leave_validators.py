"""Business rules for leave requests — previously three near-identical
overlap-checking loops existed in the view, the serializer, and a Celery
task that re-validated pending requests nightly. Now one implementation."""
from common.validators.base import BaseValidator
from leave.models import LeaveRequest


class LeaveValidator(BaseValidator):

    @classmethod
    def validate_date_range(cls, start_date, end_date):
        cls.require(start_date <= end_date, "Start date must be on or before end date.", field="start_date")

    @classmethod
    def validate_no_overlap(cls, employee, start_date, end_date, exclude_id=None):
        overlapping = LeaveRequest.objects.filter(
            employee=employee,
            status__in=[LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED],
            start_date__lte=end_date,
            end_date__gte=start_date,
        )
        if exclude_id:
            overlapping = overlapping.exclude(id=exclude_id)
        cls.require(
            not overlapping.exists(),
            "This leave request overlaps with an existing pending or approved request.",
        )

    @classmethod
    def validate_sufficient_balance(cls, balance, requested_days):
        cls.require(
            balance is not None and balance.remaining_days >= requested_days,
            "Insufficient leave balance for this request.",
            field="days_count",
        )
