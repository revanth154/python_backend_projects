from datetime import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from employees.models import Employee


class Attendance(models.Model):

    class AttendanceStatus(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        HALF_DAY = "HALF_DAY", "Half Day"
        LEAVE = "LEAVE", "Leave"
        WORK_FROM_HOME = "WFH", "Work From Home"
        HOLIDAY = "HOLIDAY", "Holiday"
        WEEKEND = "WEEKEND", "Weekend"

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )

    date = models.DateField(
        db_index=True,
    )

    check_in = models.TimeField()

    check_out = models.TimeField(
        null=True,
        blank=True,
    )

    working_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    break_hours = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    overtime_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    status = models.CharField(
        max_length=20,
        choices=AttendanceStatus.choices,
        default=AttendanceStatus.PRESENT,
        db_index=True,
    )

    remarks = models.TextField(
        blank=True,
    )

    payroll_generated = models.BooleanField(
        default=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:

        db_table = "attendance"

        ordering = [
            "-date",
            "-check_in",
        ]

        verbose_name = "Attendance"
        verbose_name_plural = "Attendance"

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "employee",
                    "date",
                ],
                name="unique_employee_attendance",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "employee",
                    "date",
                ]
            ),
            models.Index(
                fields=[
                    "status",
                ]
            ),
        ]

    # =====================================================
    # VALIDATIONS
    # =====================================================

    def clean(self):

        if self.date > timezone.localdate():
            raise ValidationError(
                {
                    "date": "Attendance date cannot be in the future."
                }
            )

        if self.check_out and self.check_out < self.check_in:
            raise ValidationError(
                {
                    "check_out": "Check-out must be after check-in."
                }
            )

        if self.payroll_generated:
            raise ValidationError(
                "Attendance cannot be modified after payroll generation."
            )

    # =====================================================
    # CALCULATIONS
    # =====================================================

    def calculate_working_hours(self):

        if not self.check_out:
            return Decimal("0.00")

        check_in_dt = datetime.combine(
            self.date,
            self.check_in,
        )

        check_out_dt = datetime.combine(
            self.date,
            self.check_out,
        )

        seconds = (
            check_out_dt - check_in_dt
        ).total_seconds()

        hours = Decimal(str(seconds)) / Decimal("3600")

        hours -= self.break_hours

        if hours < Decimal("0.00"):
            hours = Decimal("0.00")

        return hours.quantize(
            Decimal("0.01")
        )

    def calculate_overtime(self):

        if self.working_hours <= Decimal("8.00"):
            return Decimal("0.00")

        return (
            self.working_hours - Decimal("8.00")
        ).quantize(
            Decimal("0.01")
        )

    # =====================================================
    # SAVE
    # =====================================================

    def save(self, *args, **kwargs):

        self.full_clean()

        if self.check_out:
            self.working_hours = self.calculate_working_hours()
            self.overtime_hours = self.calculate_overtime()
        else:
            self.working_hours = Decimal("0.00")
            self.overtime_hours = Decimal("0.00")

        super().save(*args, **kwargs)

    # =====================================================
    # PROPERTIES
    # =====================================================

    @property
    def employee_name(self):
        return self.employee.full_name

    # =====================================================
    # STRING
    # =====================================================

    def __str__(self):
        return f"{self.employee.employee_id} - {self.date}"