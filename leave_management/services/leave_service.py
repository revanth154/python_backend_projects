"""
Module 5: Service Layer

All business logic for the leave module lives here. Views/serializers must
never touch models directly for state-changing operations - they call into
LeaveService methods only, keeping views thin and logic testable/reusable.
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .. import validators
from .. import notifications
from ..models import LeaveBalance, LeaveRequest, AuditLog


class LeaveService:
    """Encapsulates all leave-related business operations."""

    # ------------------------------------------------------------------ #
    # Core calculations
    # ------------------------------------------------------------------ #
    @staticmethod
    def calculate_leave_days(start_date, end_date, holidays=None):
        """Module 4: calculate total leave days honoring weekend/holiday policy."""
        validators.validate_dates(start_date, end_date)
        return validators.calculate_working_days(start_date, end_date, holidays=holidays)

    @staticmethod
    def get_or_create_balance(employee, leave_type, year):
        balance, created = LeaveBalance.objects.get_or_create(
            employee=employee,
            leave_type=leave_type,
            year=year,
            defaults={
                'allocated_days': Decimal(leave_type.annual_quota),
                'used_days': Decimal('0'),
            },
        )
        return balance

    @staticmethod
    def update_leave_balance(employee, leave_type, year, days_delta):
        """
        Adjust used_days by days_delta (positive to consume, negative to restore)
        and keep remaining_days in sync. Returns the updated balance.
        """
        balance = LeaveService.get_or_create_balance(employee, leave_type, year)
        new_used = balance.used_days + Decimal(days_delta)
        if new_used < 0:
            new_used = Decimal('0')
        balance.used_days = new_used
        balance.save()
        return balance

    # ------------------------------------------------------------------ #
    # Apply
    # ------------------------------------------------------------------ #
    @staticmethod
    @transaction.atomic
    def apply_leave(employee, leave_type, start_date, end_date, reason='',
                     is_hr_override=False, holidays=None):
        """Module 4 validations + create a LeaveRequest in PENDING status."""
        validators.validate_dates(start_date, end_date)
        validators.validate_not_in_past(start_date, is_hr_override=is_hr_override)
        validators.validate_no_overlap(
            employee, start_date, end_date, LeaveRequest.objects.all()
        )

        total_days = LeaveService.calculate_leave_days(start_date, end_date, holidays=holidays)
        if total_days <= 0:
            raise ValidationError('Leave duration resolves to zero working days.')

        year = start_date.year
        balance = LeaveService.get_or_create_balance(employee, leave_type, year)
        validators.validate_sufficient_balance(balance, Decimal(total_days))

        if Decimal(total_days) > Decimal(leave_type.annual_quota):
            raise ValidationError('Leave request exceeds the annual allocation for this leave type.')

        leave_request = LeaveRequest.objects.create(
            employee=employee,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            reason=reason,
            status=LeaveRequest.Status.PENDING,
        )

        AuditLog.objects.create(
            leave_request=leave_request,
            action=AuditLog.Action.APPLIED,
            performed_by=employee,
            remarks='Leave applied.',
        )
        notifications.notify_leave_applied(leave_request)
        return leave_request

    # ------------------------------------------------------------------ #
    # Approve (manager and HR share this, differentiated by `level`)
    # ------------------------------------------------------------------ #
    @staticmethod
    @transaction.atomic
    def approve_leave(leave_request, approver, level='MANAGER', comments=''):
        """
        level='MANAGER' -> moves PENDING -> MANAGER_APPROVED (no balance change yet).
        level='HR'      -> moves MANAGER_APPROVED (or PENDING, HR can fast-track) -> APPROVED,
                            deducts the leave balance and stamps approved_at.
        """
        if leave_request.status in (LeaveRequest.Status.APPROVED, LeaveRequest.Status.REJECTED,
                                     LeaveRequest.Status.CANCELLED):
            raise ValidationError(f'Cannot approve a leave request that is already {leave_request.status}.')

        if level == 'MANAGER':
            if leave_request.status != LeaveRequest.Status.PENDING:
                raise ValidationError('Only pending leave requests can be approved by a manager.')
            leave_request.status = LeaveRequest.Status.MANAGER_APPROVED
            leave_request.manager_comments = comments
            leave_request.manager_approved_by = approver
            leave_request.save()

            AuditLog.objects.create(
                leave_request=leave_request,
                action=AuditLog.Action.MANAGER_APPROVED,
                performed_by=approver,
                remarks=comments,
            )
            notifications.notify_manager_approved(leave_request)

        elif level == 'HR':
            leave_request.status = LeaveRequest.Status.APPROVED
            leave_request.hr_comments = comments
            leave_request.hr_approved_by = approver
            leave_request.approved_at = timezone.now()
            leave_request.save()

            LeaveService.update_leave_balance(
                leave_request.employee,
                leave_request.leave_type,
                leave_request.start_date.year,
                leave_request.total_days,
            )

            AuditLog.objects.create(
                leave_request=leave_request,
                action=AuditLog.Action.HR_APPROVED,
                performed_by=approver,
                remarks=comments,
            )
            notifications.notify_hr_approved(leave_request)
        else:
            raise ValidationError("level must be 'MANAGER' or 'HR'.")

        return leave_request

    # ------------------------------------------------------------------ #
    # Reject
    # ------------------------------------------------------------------ #
    @staticmethod
    @transaction.atomic
    def reject_leave(leave_request, rejected_by, level='MANAGER', comments=''):
        if leave_request.status in (LeaveRequest.Status.APPROVED, LeaveRequest.Status.REJECTED,
                                     LeaveRequest.Status.CANCELLED):
            raise ValidationError(f'Cannot reject a leave request that is already {leave_request.status}.')

        leave_request.status = LeaveRequest.Status.REJECTED
        if level == 'MANAGER':
            leave_request.manager_comments = comments
            leave_request.manager_approved_by = rejected_by
        else:
            leave_request.hr_comments = comments
            leave_request.hr_approved_by = rejected_by
        leave_request.save()

        AuditLog.objects.create(
            leave_request=leave_request,
            action=AuditLog.Action.REJECTED,
            performed_by=rejected_by,
            remarks=comments,
        )
        notifications.notify_rejected(leave_request, rejected_by_role=level)
        return leave_request

    # ------------------------------------------------------------------ #
    # Cancel
    # ------------------------------------------------------------------ #
    @staticmethod
    @transaction.atomic
    def cancel_leave(leave_request, cancelled_by):
        if leave_request.status == LeaveRequest.Status.CANCELLED:
            raise ValidationError('Leave request is already cancelled.')
        if leave_request.status == LeaveRequest.Status.REJECTED:
            raise ValidationError('Cannot cancel a rejected leave request.')

        was_approved = leave_request.status == LeaveRequest.Status.APPROVED
        leave_request.status = LeaveRequest.Status.CANCELLED
        leave_request.save()

        if was_approved:
            # Module 4: Cancelled leave restores the employee's leave balance.
            LeaveService.update_leave_balance(
                leave_request.employee,
                leave_request.leave_type,
                leave_request.start_date.year,
                -leave_request.total_days,
            )

        AuditLog.objects.create(
            leave_request=leave_request,
            action=AuditLog.Action.CANCELLED,
            performed_by=cancelled_by,
            remarks='Leave cancelled.',
        )
        notifications.notify_cancelled(leave_request)
        return leave_request

    # ------------------------------------------------------------------ #
    # Reporting helper used by both API + reports.py
    # ------------------------------------------------------------------ #
    @staticmethod
    def employee_leave_summary(employee, year=None):
        year = year or timezone.now().year
        balances = LeaveBalance.objects.filter(employee=employee, year=year).select_related('leave_type')
        summary = []
        for balance in balances:
            summary.append({
                'leave_type': balance.leave_type.code,
                'leave_type_name': balance.leave_type.name,
                'allocated_days': balance.allocated_days,
                'used_days': balance.used_days,
                'remaining_days': balance.remaining_days,
                'year': balance.year,
            })
        return summary
