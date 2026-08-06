"""
Module 10: Notifications

Simple in-app notification creator. In production this would also dispatch
email/SMS/push via a task queue (celery) - hooks are left as TODOs.
"""
from .models import Notification


def notify(recipient, message, leave_request=None):
    """Create a single in-app notification."""
    if recipient is None:
        return None
    return Notification.objects.create(
        recipient=recipient,
        leave_request=leave_request,
        message=message,
    )


def notify_leave_applied(leave_request):
    employee = leave_request.employee
    manager = employee.manager
    notify(employee, f'Your leave request ({leave_request.leave_type.code}) has been submitted.', leave_request)
    if manager:
        notify(
            manager,
            f'{employee.employee_code} applied for {leave_request.leave_type.code} leave '
            f'({leave_request.start_date} to {leave_request.end_date}).',
            leave_request,
        )
    # TODO: notify_hr_group(leave_request)


def notify_manager_approved(leave_request):
    notify(
        leave_request.employee,
        f'Your leave request ({leave_request.leave_type.code}) was approved by your manager. '
        f'Pending HR approval.',
        leave_request,
    )
    # TODO: notify HR queue for final approval


def notify_hr_approved(leave_request):
    notify(
        leave_request.employee,
        f'Your leave request ({leave_request.leave_type.code}) has been fully approved by HR.',
        leave_request,
    )


def notify_rejected(leave_request, rejected_by_role):
    notify(
        leave_request.employee,
        f'Your leave request ({leave_request.leave_type.code}) was rejected by {rejected_by_role}.',
        leave_request,
    )


def notify_cancelled(leave_request):
    notify(
        leave_request.employee,
        f'Your leave request ({leave_request.leave_type.code}) has been cancelled.',
        leave_request,
    )
    if leave_request.employee.manager:
        notify(
            leave_request.employee.manager,
            f'{leave_request.employee.employee_code} cancelled their {leave_request.leave_type.code} leave.',
            leave_request,
        )
