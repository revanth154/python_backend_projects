"""
performance/notifications.py

Notification helpers and audit-log creation for the Performance module.
Wire `send_notification` up to your project's actual notification/email
backend (e.g. Celery task, django-notifications, email backend, etc).
"""
import logging

from .models import AuditLog

logger = logging.getLogger("performance.notifications")


def send_notification(*, recipients, subject, message):
    """
    Replace this with your real notification backend
    (email / push / in-app). Defaults to logging so the module works
    out of the box without extra config.
    """
    for recipient in recipients:
        logger.info("Notify %s: %s - %s", recipient, subject, message)


def _log_and_notify(action, target, recipients, message):
    from .models import Goal, PerformanceReview  # local import to avoid cycles

    if isinstance(target, Goal):
        employee = target.employee
        cycle = target.performance_cycle
    elif isinstance(target, PerformanceReview):
        employee = target.employee
        cycle = target.performance_cycle
    else:
        employee, cycle = None, None

    AuditLog.objects.create(
        action=action,
        employee=employee,
        performance_cycle=cycle,
        details=message,
    )
    send_notification(recipients=recipients, subject=action, message=message)


def notify_goal_assigned(goal):
    _log_and_notify(
        AuditLog.Action.GOAL_ASSIGNED,
        goal,
        recipients=[goal.employee],
        message=f"Goal '{goal.title}' assigned for cycle {goal.performance_cycle}.",
    )


def notify_goal_updated(goal):
    _log_and_notify(
        AuditLog.Action.GOAL_UPDATED,
        goal,
        recipients=[goal.employee],
        message=f"Goal '{goal.title}' updated.",
    )


def notify_self_review_submitted(review):
    manager = getattr(review.employee, "manager", None)
    recipients = [review.employee] + ([manager] if manager else [])
    _log_and_notify(
        AuditLog.Action.SELF_REVIEW_SUBMITTED,
        review,
        recipients=recipients,
        message=f"{review.employee} submitted self review for {review.performance_cycle}.",
    )


def notify_manager_review_completed(review):
    _log_and_notify(
        AuditLog.Action.MANAGER_REVIEW_COMPLETED,
        review,
        recipients=[review.employee],
        message=f"Manager review completed for {review.employee} / {review.performance_cycle}.",
    )


def notify_hr_approval(review):
    manager = getattr(review.employee, "manager", None)
    recipients = [review.employee] + ([manager] if manager else [])
    _log_and_notify(
        AuditLog.Action.HR_APPROVAL,
        review,
        recipients=recipients,
        message=f"HR approved review for {review.employee} / {review.performance_cycle}.",
    )


def notify_final_rating_published(review):
    manager = getattr(review.employee, "manager", None)
    recipients = [review.employee] + ([manager] if manager else [])
    _log_and_notify(
        AuditLog.Action.FINAL_RATING_PUBLISHED,
        review,
        recipients=recipients,
        message=(
            f"Final rating {review.final_rating} published for {review.employee} "
            f"/ {review.performance_cycle}."
        ),
    )
