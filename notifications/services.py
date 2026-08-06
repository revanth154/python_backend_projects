import logging

from django.conf import settings
from django.core.mail import send_mail

from accounts.models import User
from .models import Notification

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Enterprise Notification Service.

    Responsibilities:
    - Create in-app notifications
    - Send email notifications
    - Keep business modules independent
    """

    @staticmethod
    def notify(
        employee,
        notification_type,
        title,
        message,
    ):
        """
        Create notification and send email.
        """

        recipient = User.objects.filter(
            employee_id=employee.employee_id,
        ).first()

        notification = Notification.objects.create(
            recipient=recipient,
            employee=employee,
            notification_type=notification_type,
            title=title,
            message=message,
        )

        email_sent = NotificationService._send_email(
            employee.email,
            title,
            message,
        )

        if email_sent:
            notification.email_sent = True
            notification.save(update_fields=["email_sent"])

        return notification

    @staticmethod
    def _send_email(
        to_email,
        subject,
        message,
    ):
        """
        Send notification email.
        """

        if not to_email:
            return False

        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=getattr(
                    settings,
                    "DEFAULT_FROM_EMAIL",
                    "no-reply@enterprise-hrms.local",
                ),
                recipient_list=[to_email],
                fail_silently=False,
            )

            return True

        except Exception:
            logger.exception(
                "Failed to send email notification to %s",
                to_email,
            )
            return False
    
    @staticmethod
    def notify_leave_applied(leave):
        """
        Notify employee when leave is applied.
        """

        NotificationService.notify(
            employee=leave.employee,
            notification_type="LEAVE_APPLIED",
            title="Leave Request Submitted",
            message=(
                f"Your leave request for "
                f"{leave.leave_type.name} "
                f"from {leave.start_date} "
                f"to {leave.end_date} "
                f"has been submitted successfully "
                f"and is pending manager approval."
            ),
        )

    @staticmethod
    def notify_leave_manager_approved(leave):
        """
        Notify employee after manager approval.
        """

        NotificationService.notify(
            employee=leave.employee,
            notification_type="LEAVE_MANAGER_APPROVED",
            title="Manager Approved Your Leave",
            message=(
                f"Your leave request for "
                f"{leave.leave_type.name} "
                f"from {leave.start_date} "
                f"to {leave.end_date} "
                f"has been approved by your manager "
                f"and forwarded to HR."
            ),
        )

    @staticmethod
    def notify_leave_hr_approved(leave):
        """
        Notify employee after HR approval.
        """

        NotificationService.notify(
            employee=leave.employee,
            notification_type="LEAVE_HR_APPROVED",
            title="Leave Approved",
            message=(
                f"Your leave request for "
                f"{leave.leave_type.name} "
                f"from {leave.start_date} "
                f"to {leave.end_date} "
                f"has been fully approved."
            ),
        )

    @staticmethod
    def notify_leave_rejected(leave):
        """
        Notify employee after rejection.
        """

        NotificationService.notify(
            employee=leave.employee,
            notification_type="LEAVE_REJECTED",
            title="Leave Rejected",
            message=(
                f"Your leave request for "
                f"{leave.leave_type.name} "
                f"from {leave.start_date} "
                f"to {leave.end_date} "
                f"has been rejected."
            ),
        )

    @staticmethod
    def notify_leave_cancelled(leave):
        """
        Notify employee after cancellation.
        """

        NotificationService.notify(
            employee=leave.employee,
            notification_type="LEAVE_CANCELLED",
            title="Leave Cancelled",
            message=(
                f"Your leave request for "
                f"{leave.leave_type.name} "
                f"from {leave.start_date} "
                f"to {leave.end_date} "
                f"has been cancelled successfully."
            ),
        )