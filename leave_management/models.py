from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from employees.models import Employee


class LeaveType(models.Model):
    """
    Master table for Leave Types.
    """

    name = models.CharField(
        max_length=100,
        unique=True,
    )

    code = models.CharField(
        max_length=10,
        unique=True,
    )

    annual_quota = models.PositiveIntegerField()

    is_paid = models.BooleanField(
        default=True,
    )

    description = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "leave_types"
        ordering = ["name"]
        verbose_name = "Leave Type"
        verbose_name_plural = "Leave Types"

    def __str__(self):
        # Expected: Casual Leave (CL)
        return f"{self.name} ({self.code})"


class LeaveBalance(models.Model):
    """
    Employee yearly leave balance.
    """

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="leave_balances",
    )

    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.CASCADE,
        related_name="leave_balances",
    )

    year = models.PositiveIntegerField()

    allocated_days = models.PositiveIntegerField()

    used_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=Decimal("0.0"),
    )

    remaining_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "leave_balances"
        ordering = ["employee", "leave_type"]
        unique_together = (
            "employee",
            "leave_type",
            "year",
        )

    def save(self, *args, **kwargs):
        self.remaining_days = (
            Decimal(self.allocated_days)
            - self.used_days
        )
        super().save(*args, **kwargs)

    def __str__(self):
        # Expected: EMP001 - SL (2026)
        return (
            f"{self.employee.employee_id} - "
            f"{self.leave_type.code} "
            f"({self.year})"
        )


class LeaveStatus(models.TextChoices):
    PENDING_MANAGER = (
        "PENDING_MANAGER",
        "Pending Manager",
    )

    PENDING_HR = (
        "PENDING_HR",
        "Pending HR",
    )

    APPROVED = (
        "APPROVED",
        "Approved",
    )

    REJECTED = (
        "REJECTED",
        "Rejected",
    )

    CANCELLED = (
        "CANCELLED",
        "Cancelled",
    )


class LeaveRequest(models.Model):
    """
    Employee Leave Request.
    """

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="leave_requests",
    )

    leave_type = models.ForeignKey(
        LeaveType,
        on_delete=models.PROTECT,
        related_name="leave_requests",
    )

    start_date = models.DateField()

    end_date = models.DateField()

    total_days = models.DecimalField(
        max_digits=5,
        decimal_places=1,
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=30,
        choices=LeaveStatus.choices,
        default=LeaveStatus.PENDING_MANAGER,
    )

    manager_comments = models.TextField(
        blank=True,
    )

    hr_comments = models.TextField(
        blank=True,
    )

    applied_at = models.DateTimeField(
        auto_now_add=True,
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "leave_requests"
        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["employee"]),
            models.Index(fields=["status"]),
            models.Index(fields=["start_date"]),
            models.Index(fields=["end_date"]),
        ]

    def clean(self):
        """
        Validate leave request.
        """

        if self.end_date < self.start_date:
            raise ValidationError(
                "End date cannot be before start date."
            )

        if self.start_date < timezone.now().date():
            raise ValidationError(
                "Leave cannot start in the past."
            )

        overlapping_leave = LeaveRequest.objects.filter(
            employee=self.employee,
            start_date__lte=self.end_date,
            end_date__gte=self.start_date,
        ).exclude(
            pk=self.pk,
        ).exclude(
            status__in=[
                LeaveStatus.REJECTED,
                LeaveStatus.CANCELLED,
            ]
        )

        if overlapping_leave.exists():
            raise ValidationError(
                "Overlapping leave request exists."
            )

    def save(self, *args, **kwargs):
        self.full_clean()

        self.total_days = Decimal(
            (self.end_date - self.start_date).days + 1
        )

        super().save(*args, **kwargs)

    def __str__(self):
        # Expected: EMP001 | CL | PENDING_MANAGER
        return (
            f"{self.employee.employee_id} | "
            f"{self.leave_type.code} | "
            f"{self.status}"
        )