"""
performance/models.py

Models for the Performance Management module:
- PerformanceCycle
- Goal (KPI & OKR management, Goal Assignment, per-goal Self/Manager ratings)
- PerformanceReview (Self Appraisal, Manager Evaluation, Final Rating)
- HRReview (dedicated HR Review step, separate from the review itself)
- PromotionRecommendation
- IncrementRecommendation
- AuditLog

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


class Objective(TimeStampedModel):
    """
    OKR container. An Objective belongs to an employee+cycle and holds
    multiple measurable KeyResults. Plain KPI-only goals don't need this -
    use Goal with goal_type=KPI directly for those.
    """
    employee = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.CASCADE, related_name="objectives"
    )
    performance_cycle = models.ForeignKey(
        PerformanceCycle, on_delete=models.CASCADE, related_name="objectives"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["employee", "performance_cycle"]

    def __str__(self):
        return f"{self.title} - {self.employee}"

    @property
    def progress_percentage(self):
        """Average progress across all key results, 0-100."""
        results = list(self.key_results.all())
        if not results:
            return Decimal("0.00")
        total = sum((kr.progress_percentage for kr in results), Decimal("0.00"))
        return round(total / len(results), 2)


class KeyResult(TimeStampedModel):
    objective = models.ForeignKey(
        Objective, on_delete=models.CASCADE, related_name="key_results"
    )
    title = models.CharField(max_length=255)
    target_value = models.DecimalField(max_digits=12, decimal_places=2)
    achieved_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit = models.CharField(max_length=50, blank=True, default="")

    class Meta:
        ordering = ["objective", "id"]

    def __str__(self):
        return f"{self.title} ({self.objective})"

    @property
    def progress_percentage(self):
        if not self.target_value:
            return Decimal("0.00")
        pct = (Decimal(self.achieved_value) / Decimal(self.target_value)) * 100
        return min(max(pct, Decimal("0.00")), Decimal("100.00"))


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
    assigned_by = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="goals_assigned",
    )
    # Optional link back to an OKR container, when goal_type == OKR.
    objective = models.ForeignKey(
        Objective, on_delete=models.SET_NULL, null=True, blank=True, related_name="goals"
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

    # Per-goal Self Appraisal
    self_rating = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    self_comments = models.TextField(blank=True, default="")
    self_submitted_at = models.DateTimeField(null=True, blank=True)

    # Per-goal Manager Evaluation
    manager_rating = models.DecimalField(
        max_digits=3, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    manager_comments = models.TextField(blank=True, default="")
    manager_reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["employee", "performance_cycle"]

    def __str__(self):
        return f"{self.title} - {self.employee}"

    def clean(self):
        # Guard against a common data-integrity mistake: total weightage per
        # employee+cycle should sum to 100. Only checked once employee and
        # performance_cycle are set (both required FKs, so this is safe post-save).
        if self.employee_id and self.performance_cycle_id:
            qs = Goal.objects.filter(
                employee_id=self.employee_id,
                performance_cycle_id=self.performance_cycle_id,
            ).exclude(pk=self.pk)
            total = sum((g.weightage for g in qs), Decimal("0.00")) + (self.weightage or Decimal("0.00"))
            if total > 100:
                raise ValidationError(
                    f"Total weightage for this employee/cycle would be {total}%, exceeds 100%."
                )

    @property
    def achievement_percentage(self):
        """Goal achievement as a percentage of target (0-100), capped at 100."""
        if self.objective_id:
            return self.objective.progress_percentage
        if not self.target_value:
            return Decimal("0.00")
        if self.achieved_value is None:
            return Decimal("0.00")
        pct = (Decimal(self.achieved_value) / Decimal(self.target_value)) * 100
        return min(pct, Decimal("100.00"))

    def submit_self_appraisal(self, rating, comments=""):
        self.self_rating = rating
        self.self_comments = comments
        self.self_submitted_at = timezone.now()
        self.save(update_fields=["self_rating", "self_comments", "self_submitted_at", "updated_at"])

    def submit_manager_evaluation(self, rating, comments=""):
        self.manager_rating = rating
        self.manager_comments = comments
        self.manager_reviewed_at = timezone.now()
        self.save(update_fields=["manager_rating", "manager_comments", "manager_reviewed_at", "updated_at"])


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

    # --- Workflow helpers -------------------------------------------------

    @property
    def goals(self):
        return Goal.objects.filter(employee=self.employee, performance_cycle=self.performance_cycle)

    def submit_self_appraisal(self, overall_comments=""):
        """Roll up per-goal self ratings (weighted) into the review-level self_rating."""
        goals = list(self.goals)
        rated = [g for g in goals if g.self_rating is not None]
        if not rated:
            raise ValidationError("No goals have a self_rating yet.")
        total_weight = sum((g.weightage for g in rated), Decimal("0.00")) or Decimal("1.00")
        weighted = sum((g.self_rating * g.weightage for g in rated), Decimal("0.00"))
        self.self_rating = round(weighted / total_weight, 2)
        self.self_comments = overall_comments
        self.status = self.Status.SELF_SUBMITTED
        self.save(update_fields=["self_rating", "self_comments", "status", "updated_at"])
        AuditLog.objects.create(
            action=AuditLog.Action.SELF_REVIEW_SUBMITTED,
            employee=self.employee,
            performance_cycle=self.performance_cycle,
            details=f"Self rating: {self.self_rating}",
        )

    def submit_manager_evaluation(self, overall_comments=""):
        """Roll up per-goal manager ratings (weighted) into the review-level manager_rating."""
        goals = list(self.goals)
        rated = [g for g in goals if g.manager_rating is not None]
        if not rated:
            raise ValidationError("No goals have a manager_rating yet.")
        total_weight = sum((g.weightage for g in rated), Decimal("0.00")) or Decimal("1.00")
        weighted = sum((g.manager_rating * g.weightage for g in rated), Decimal("0.00"))
        self.manager_rating = round(weighted / total_weight, 2)
        self.manager_comments = overall_comments
        self.status = self.Status.MANAGER_REVIEWED
        self.save(update_fields=["manager_rating", "manager_comments", "status", "updated_at"])
        AuditLog.objects.create(
            action=AuditLog.Action.MANAGER_REVIEW_COMPLETED,
            employee=self.employee,
            performance_cycle=self.performance_cycle,
            details=f"Manager rating: {self.manager_rating}",
        )

    def compute_final_rating(self, self_weight=Decimal("0.3"), manager_weight=Decimal("0.7")):
        """
        Final rating = weighted blend of self and manager ratings.
        Manager rating is weighted higher by default (0.7) since it's the
        more objective input; adjust weights to match your HR policy.
        """
        if self.manager_rating is None:
            raise ValidationError("Cannot compute final rating before manager evaluation is complete.")
        if self.self_rating is None:
            self.final_rating = self.manager_rating
        else:
            self.final_rating = round(
                (self.self_rating * self_weight) + (self.manager_rating * manager_weight), 2
            )
        return self.final_rating

    def publish_final_rating(self):
        self.compute_final_rating()
        self.status = self.Status.COMPLETED
        self.mark_reviewed_now()
        self.save(update_fields=["final_rating", "status", "review_date", "updated_at"])
        AuditLog.objects.create(
            action=AuditLog.Action.FINAL_RATING_PUBLISHED,
            employee=self.employee,
            performance_cycle=self.performance_cycle,
            details=f"Final rating: {self.final_rating}",
        )


class HRReview(TimeStampedModel):
    """Dedicated HR Review step - a distinct approval gate on top of PerformanceReview."""

    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        SENT_BACK = "sent_back", "Sent Back for Revision"
        REJECTED = "rejected", "Rejected"

    performance_review = models.OneToOneField(
        PerformanceReview, on_delete=models.CASCADE, related_name="hr_review"
    )
    reviewed_by = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="hr_reviews_done",
    )
    decision = models.CharField(max_length=20, choices=Decision.choices, default=Decision.PENDING)
    comments = models.TextField(blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"HR Review: {self.performance_review} ({self.decision})"

    def approve(self, reviewed_by, comments=""):
        self.decision = self.Decision.APPROVED
        self.reviewed_by = reviewed_by
        self.comments = comments
        self.reviewed_at = timezone.now()
        self.save()
        self.performance_review.hr_comments = comments
        self.performance_review.status = PerformanceReview.Status.HR_APPROVED
        self.performance_review.save(update_fields=["hr_comments", "status", "updated_at"])
        AuditLog.objects.create(
            action=AuditLog.Action.HR_APPROVAL,
            employee=self.performance_review.employee,
            performance_cycle=self.performance_review.performance_cycle,
            details=f"HR approved by {reviewed_by}",
        )

    def send_back(self, reviewed_by, comments=""):
        self.decision = self.Decision.SENT_BACK
        self.reviewed_by = reviewed_by
        self.comments = comments
        self.reviewed_at = timezone.now()
        self.save()
        self.performance_review.status = PerformanceReview.Status.MANAGER_REVIEWED
        self.performance_review.save(update_fields=["status", "updated_at"])


class PromotionRecommendation(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    performance_review = models.OneToOneField(
        PerformanceReview, on_delete=models.CASCADE, related_name="promotion_recommendation"
    )
    recommended_by = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="promotions_recommended",
    )
    current_designation = models.CharField(max_length=100, blank=True, default="")
    recommended_designation = models.CharField(max_length=100)
    justification = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    effective_date = models.DateField(null=True, blank=True)
    approved_by = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="promotions_approved",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Promotion: {self.performance_review.employee} -> {self.recommended_designation}"


class IncrementRecommendation(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    performance_review = models.OneToOneField(
        PerformanceReview, on_delete=models.CASCADE, related_name="increment_recommendation"
    )
    recommended_by = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="increments_recommended",
    )
    recommended_percentage = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(50)],
    )
    approved_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(50)],
    )
    justification = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    effective_date = models.DateField(null=True, blank=True)
    approved_by = models.ForeignKey(
        EMPLOYEE_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="increments_approved",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Increment: {self.performance_review.employee} -> {self.recommended_percentage}%"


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
