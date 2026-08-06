from django.db import models

from accounts.models import User
from employees.models import Employee


class Notification(models.Model):
    """
    In-app notification record. Also serves as the audit trail for
    emails sent by NotificationService (see notifications/services.py).
    """

    NOTIFICATION_TYPES = (
        ("LEAVE_APPLIED", "Leave Applied"),
        ("LEAVE_MANAGER_APPROVED", "Leave Manager Approved"),
        ("LEAVE_HR_APPROVED", "Leave HR Approved"),
        ("LEAVE_REJECTED", "Leave Rejected"),
        ("PAYROLL_GENERATED", "Payroll Generated"),
        ("GENERAL", "General"),
    )

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
        help_text="User account to notify in-app, if one exists for the employee.",
    )

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
        help_text="Employee this notification concerns (used as the email target).",
    )

    notification_type = models.CharField(
        max_length=30,
        choices=NOTIFICATION_TYPES,
        default="GENERAL",
    )

    title = models.CharField(max_length=200)

    message = models.TextField()

    is_read = models.BooleanField(default=False)

    email_sent = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.notification_type} - {self.title}"
