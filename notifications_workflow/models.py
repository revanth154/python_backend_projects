from django.conf import settings
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class ModuleChoices(models.TextChoices):
    """Every HRMS module that can plug into this engine."""
    LEAVE = "leave", "Leave"
    ATTENDANCE = "attendance", "Attendance"
    PAYROLL = "payroll", "Payroll"
    RECRUITMENT = "recruitment", "Recruitment"
    PERFORMANCE = "performance", "Performance"
    ASSETS = "assets", "Assets"
    GENERAL = "general", "General"


class ApprovalStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    CANCELLED = "cancelled", "Cancelled"


class ApprovalAction(models.TextChoices):
    STARTED = "started", "Started"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class NotificationTemplate(models.Model):
    """
    Reusable message templates keyed by a unique code + event, e.g.
    code="LEAVE_APPROVED", module="leave", event="LEAVE_APPROVED".
    title_template/message_template support str.format() placeholders,
    e.g. "Hi {employee_name}, your leave from {start_date} was approved."
    """
    code = models.CharField(max_length=100, unique=True)
    module = models.CharField(max_length=20, choices=ModuleChoices.choices, default=ModuleChoices.GENERAL)
    event = models.CharField(max_length=100, help_text="e.g. LEAVE_APPROVED, ASSET_ASSIGNED")
    title_template = models.CharField(max_length=255)
    message_template = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["module", "event"]

    def __str__(self):
        return f"{self.code} ({self.module})"

    def render(self, context: dict):
        context = context or {}
        title = self.title_template.format(**context)
        message = self.message_template.format(**context)
        return title, message


class Notification(models.Model):
    """A single in-app notification belonging to exactly one user."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    template = models.ForeignKey(
        NotificationTemplate, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="notifications"
    )
    module = models.CharField(max_length=20, choices=ModuleChoices.choices, default=ModuleChoices.GENERAL)
    title = models.CharField(max_length=255)
    message = models.TextField()
    reference_type = models.CharField(
        max_length=100, blank=True, null=True,
        help_text="e.g. LeaveRequest, AssetAssignment, ApprovalRequest"
    )
    reference_id = models.PositiveIntegerField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["module"]),
            models.Index(fields=["reference_type", "reference_id"]),
        ]

    def __str__(self):
        return f"{self.title} -> {self.user}"

    def mark_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at"])
        return self

    def mark_unread(self):
        if self.is_read:
            self.is_read = False
            self.read_at = None
            self.save(update_fields=["is_read", "read_at"])
        return self


class ApprovalWorkflow(models.Model):
    """A reusable, configurable multi-level approval workflow definition."""
    name = models.CharField(max_length=150)
    module = models.CharField(max_length=20, choices=ModuleChoices.choices)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["module", "name"]
        unique_together = ("name", "module")

    def __str__(self):
        return f"{self.name} [{self.module}]"

    @property
    def total_steps(self):
        return self.steps.count()


class ApprovalStep(models.Model):
    """
    One ordered step of a workflow. An approver can be assigned either by
    role (Group) for role-based approval, or by a specific user.
    """
    workflow = models.ForeignKey(ApprovalWorkflow, on_delete=models.CASCADE, related_name="steps")
    step_order = models.PositiveIntegerField()
    step_name = models.CharField(max_length=150)
    approver_role = models.ForeignKey(
        Group, on_delete=models.PROTECT, related_name="approval_steps", null=True, blank=True
    )
    approver_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="assigned_approval_steps"
    )
    is_mandatory = models.BooleanField(default=True)

    class Meta:
        ordering = ["workflow", "step_order"]
        unique_together = ("workflow", "step_order")

    def __str__(self):
        return f"Step {self.step_order}: {self.step_name}"

    def clean(self):
        if not self.approver_role_id and not self.approver_user_id:
            raise ValidationError("Either approver_role or approver_user must be set.")

    def save(self, *args, **kwargs):
        self.full_clean(exclude=[f.name for f in self._meta.fields if f.name not in ("approver_role", "approver_user")])
        super().save(*args, **kwargs)


class ApprovalRequest(models.Model):
    """
    A running instance of an ApprovalWorkflow attached to a specific
    business object in another module (e.g. a LeaveRequest row, an
    AssetAssignment row). Tracks current step + overall status, and
    updates automatically as the workflow engine drives it forward.
    """
    workflow = models.ForeignKey(ApprovalWorkflow, on_delete=models.PROTECT, related_name="requests")
    module = models.CharField(max_length=20, choices=ModuleChoices.choices)
    reference_type = models.CharField(max_length=100)
    reference_id = models.PositiveIntegerField()
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="approval_requests"
    )
    current_step = models.ForeignKey(
        ApprovalStep, on_delete=models.SET_NULL, null=True, blank=True, related_name="active_requests"
    )
    status = models.CharField(max_length=20, choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["module", "reference_type", "reference_id"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"ApprovalRequest #{self.pk} ({self.module}:{self.reference_id}) - {self.status}"


class ApprovalHistory(models.Model):
    """
    Immutable audit trail: one row per decision made against an
    ApprovalRequest. Rows can never be edited or deleted once created.
    """
    request = models.ForeignKey(ApprovalRequest, on_delete=models.CASCADE, related_name="history")
    step = models.ForeignKey(ApprovalStep, on_delete=models.PROTECT, related_name="history")
    action = models.CharField(max_length=20, choices=ApprovalAction.choices)
    acted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="approval_actions"
    )
    remarks = models.TextField(blank=True)
    acted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["acted_at"]
        verbose_name_plural = "Approval histories"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("ApprovalHistory records are immutable and cannot be edited.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("ApprovalHistory records cannot be deleted.")

    def __str__(self):
        return f"{self.request_id} - {self.action} by {self.acted_by}"
