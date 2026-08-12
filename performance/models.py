"""
performance/models.py

Models for the Performance Management module:
- PerformanceCycle
- Goal
- PerformanceReview

Assumes an `employees` app with an `Employee` model (with a FK/relation to a
manager and a department). Adjust `EMPLOYEE_MODEL` below if your project uses
a different app label / model name.
"""
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

EMPLOYEE_MODEL = getattr(settings, "PERFORMANCE_EMPLOYEE_MODEL", "employees.Employee")


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class PerformanceCycle(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        CLOSED = "closed", "Closed"

    cycle_name = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.cycle_name} ({self.status})"

    def clean(self):
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError("start_date must be before end_date.")

    @property
    def is_active(self):
        return self.status == self.Status.ACTIVE


class Goal(TimeStampedModel):
    class GoalType(models.TextChoices):
        KPI = "kpi", "KPI"
        OKR = "okr", "OKR"
        PROJECT = "project_goal", "Project Goal"
        LEARNING = "learning_goal", "Learning Goal"

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not Started"
        IN_PROGRESS = "in_progress", "In Progress"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.CASCADE, related_name="goals"
    )
    performance_cycle = models.ForeignKey(
        PerformanceCycle, on_delete=models.CASCADE, related_name="goals"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    goal_type = models.CharField(max_length=20, choices=GoalType.choices)
    weightage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Weightage percentage for this goal (all goals for an "
        "employee+cycle must sum to 100).",
    )
    target_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    achieved_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NOT_STARTED
    )

    class Meta:
        ordering = ["employee", "performance_cycle"]

    def __str__(self):
        return f"{self.title} - {self.employee}"

    @property
    def achievement_percentage(self):
        """Goal achievement as a percentage of target (0-100), capped at 100."""
        if not self.target_value:
            return Decimal("0.00")
        if self.achieved_value is None:
            return Decimal("0.00")
        pct = (Decimal(self.achieved_value) / Decimal(self.target_value)) * 100
        return min(pct, Decimal("100.00"))


class PerformanceReview(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SELF_SUBMITTED = "self_submitted", "Self Submitted"
        MANAGER_REVIEWED = "manager_reviewed", "Manager Reviewed"
        HR_APPROVED = "hr_approved", "HR Approved"
        COMPLETED = "completed", "Completed"

    employee = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.CASCADE, related_name="performance_reviews"
    )
    performance_cycle = models.ForeignKey(
        PerformanceCycle, on_delete=models.CASCADE, related_name="reviews"
    )
    self_rating = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    manager_rating = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    final_rating = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    self_comments = models.TextField(blank=True, default="")
    manager_comments = models.TextField(blank=True, default="")
    hr_comments = models.TextField(blank=True, default="")
    promotion_recommended = models.BooleanField(default=False)
    increment_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(30)],
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    review_date = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("employee", "performance_cycle")

    def __str__(self):
        return f"Review: {self.employee} / {self.performance_cycle} ({self.status})"

    def mark_reviewed_now(self):
        self.review_date = timezone.now()


class AuditLog(models.Model):
    """Audit trail for key actions in the Performance module (Module 9)."""

    class Action(models.TextChoices):
        GOAL_ASSIGNED = "goal_assigned", "Goal Assigned"
        GOAL_UPDATED = "goal_updated", "Goal Updated"
        SELF_REVIEW_SUBMITTED = "self_review_submitted", "Self Review Submitted"
        MANAGER_REVIEW_COMPLETED = "manager_review_completed", "Manager Review Completed"
        HR_APPROVAL = "hr_approval", "HR Approval"
        FINAL_RATING_PUBLISHED = "final_rating_published", "Final Rating Published"

    action = models.CharField(max_length=40, choices=Action.choices)
    employee = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="performance_audit_logs",
    )
    performance_cycle = models.ForeignKey(
        PerformanceCycle, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="audit_logs",
    )
    details = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.created_at:%Y-%m-%d %H:%M}] {self.action} - {self.employee}"
