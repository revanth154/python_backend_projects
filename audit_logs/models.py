from django.db import models


class AuditLog(models.Model):

    ACTIONS = (
        ("LOGIN", "Login"),
        ("LOGOUT", "Logout"),
        ("CREATE", "Create"),
        ("UPDATE", "Update"),
        ("DELETE", "Delete"),
        ("LEAVE_APPROVED", "Leave Approved"),
        ("PAYROLL_GENERATED", "Payroll Generated"),
    )

    user_email = models.EmailField()

    action = models.CharField(
        max_length=30,
        choices=ACTIONS,
    )

    module = models.CharField(
        max_length=100,
    )

    description = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user_email} - {self.action}"