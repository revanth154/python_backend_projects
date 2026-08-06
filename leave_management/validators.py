from decimal import Decimal
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import (
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
)


class LeaveValidator:
    """
    Enterprise Leave Validation Service.
    Contains all business validations for leave management.
    """

    @staticmethod
    def validate_leave_dates(start_date, end_date):
        """
        Validate leave dates.
        """

        today = timezone.now().date()

        if start_date < today:
            raise ValidationError(
                "Leave cannot start in the past."
            )

        if end_date < start_date:
            raise ValidationError(
                "End date cannot be before start date."
            )

    @staticmethod
    def validate_reason(reason):
        """
        Validate leave reason.
        """

        if not reason:
            raise ValidationError(
                "Reason is required."
            )

        if len(reason.strip()) < 5:
            raise ValidationError(
                "Reason must contain at least 5 characters."
            )

        if len(reason.strip()) > 500:
            raise ValidationError(
                "Reason cannot exceed 500 characters."
            )

    @staticmethod
    def validate_leave_duration(start_date, end_date):
        """
        Validate leave duration.
        """

        total_days = (
            end_date - start_date
        ).days + 1

        if total_days <= 0:
            raise ValidationError(
                "Invalid leave duration."
            )

        return Decimal(total_days)

    @staticmethod
    def validate_overlap(
        employee,
        start_date,
        end_date,
    ):
        """
        Prevent overlapping leave requests.
        """

        overlap = LeaveRequest.objects.filter(
            employee=employee,
            start_date__lte=end_date,
            end_date__gte=start_date,
        ).exclude(
            status__in=[
                LeaveStatus.REJECTED,
                LeaveStatus.CANCELLED,
            ]
        )

        if overlap.exists():
            raise ValidationError(
                "Overlapping leave request already exists."
            )

    @staticmethod
    def validate_balance(
        employee,
        leave_type,
        year,
        total_days,
    ):
        """
        Validate employee leave balance.
        """

        balance = LeaveBalance.objects.filter(
            employee=employee,
            leave_type=leave_type,
            year=year,
        ).first()

        if balance is None:
            raise ValidationError(
                "Leave balance not initialized."
            )

        if balance.remaining_days < Decimal(total_days):
            raise ValidationError(
                "Insufficient leave balance."
            )

        return balance

    @staticmethod
    def validate_annual_quota(
        balance,
        total_days,
    ):
        """
        Validate annual quota.
        """

        if (
            balance.used_days + Decimal(total_days)
            > balance.allocated_days
        ):
            raise ValidationError(
                "Annual leave quota exceeded."
            )

    @staticmethod
    def validate_cancel(leave):
        """
        Validate leave cancellation.
        """

        if leave.status == LeaveStatus.CANCELLED:
            raise ValidationError(
                "Leave has already been cancelled."
            )

        if leave.status == LeaveStatus.REJECTED:
            raise ValidationError(
                "Rejected leave cannot be cancelled."
            )

    @staticmethod
    def validate_manager_approval(leave):
        """
        Validate manager approval workflow.
        """

        if leave.status != LeaveStatus.PENDING_MANAGER:
            raise ValidationError(
                "Leave is not pending manager approval."
            )

    @staticmethod
    def validate_hr_approval(leave):
        """
        Validate HR approval workflow.
        """

        if leave.status != LeaveStatus.PENDING_HR:
            raise ValidationError(
                "Leave is not pending HR approval."
            )

    @staticmethod
    def validate_edit_permission(leave):
        """
        Approved leave cannot be edited.
        """

        if leave.status == LeaveStatus.APPROVED:
            raise ValidationError(
                "Approved leave cannot be modified."
            )

    @staticmethod
    def validate_rejection(leave):
        """
        Validate rejection.
        """

        if leave.status in [
            LeaveStatus.REJECTED,
            LeaveStatus.CANCELLED,
        ]:
            raise ValidationError(
                "Leave has already been processed."
            )

    @staticmethod
    def validate_weekend_policy(start_date, end_date):
        """
        Company weekend policy.
        """

        current = start_date

        while current <= end_date:

            if current.weekday() in [5, 6]:
                raise ValidationError(
                    "Leave cannot include weekends."
                )

            current += timedelta(days=1)

    @staticmethod
    def validate_leave_status(leave):
        """
        Ensure leave is still pending.
        """

        if leave.status in [
            LeaveStatus.APPROVED,
            LeaveStatus.REJECTED,
            LeaveStatus.CANCELLED,
        ]:
            raise ValidationError(
                "Leave request has already been processed."
            )

    @staticmethod
    def validate_employee(employee):
        """
        Validate employee object.
        """

        if employee is None:
            raise ValidationError(
                "Employee not found."
            )