from django.db import models
from django.core.validators import MinValueValidator
from employees.models import Employee


# =====================================================
# Existing Payroll Model (KEEP for backward compatibility)
# =====================================================

class Payroll(models.Model):
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="payrolls"
    )

    month = models.PositiveIntegerField()
    year = models.PositiveIntegerField()

    basic_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    allowances = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    deductions = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    net_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payroll"
        ordering = ["-year", "-month"]
        unique_together = ("employee", "month", "year")

    def __str__(self):
        return f"{self.employee.employee_id} - {self.month}/{self.year}"


# =====================================================
# Sprint 3 Salary Structure Model
# =====================================================

class SalaryStructure(models.Model):

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"

    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (INACTIVE, "Inactive"),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="salary_structures"
    )

    basic_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    house_rent_allowance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    special_allowance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    travel_allowance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    medical_allowance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    provident_fund = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    professional_tax = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    income_tax = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    other_deductions = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    effective_from = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=ACTIVE
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-effective_from"]
        indexes = [
            models.Index(fields=["employee"]),
            models.Index(fields=["status"]),
            models.Index(fields=["effective_from"]),
        ]

    def __str__(self):
        return f"{self.employee} Salary Structure"

class PayrollRun(models.Model):

    DRAFT = "DRAFT"
    PROCESSING = "PROCESSING"
    APPROVED = "APPROVED"
    RELEASED = "RELEASED"

    STATUS_CHOICES = [
        (DRAFT, "Draft"),
        (PROCESSING, "Processing"),
        (APPROVED, "Approved"),
        (RELEASED, "Released"),
    ]

    payroll_month = models.PositiveSmallIntegerField()
    payroll_year = models.PositiveIntegerField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=DRAFT,
    )

    processed_by = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_payrolls",
    )

    processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    approved_by = models.ForeignKey(
        Employee,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_payrolls",
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    remarks = models.TextField(
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-payroll_year", "-payroll_month"]

        constraints = [
            models.UniqueConstraint(
                fields=["payroll_month", "payroll_year"],
                name="unique_payroll_run",
            )
        ]

        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["payroll_month", "payroll_year"]),
        ]

    def __str__(self):

        return f"{self.payroll_month}/{self.payroll_year} - {self.status}"
class Payslip(models.Model):

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name="payslips",
    )

    payroll_run = models.ForeignKey(
        PayrollRun,
        on_delete=models.CASCADE,
        related_name="payslips",
    )

    gross_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    total_deductions = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    net_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    working_days = models.PositiveIntegerField(default=0)
    present_days = models.PositiveIntegerField(default=0)
    leave_days = models.PositiveIntegerField(default=0)

    overtime_hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
    )

    pdf_path = models.FileField(
        upload_to="payslips/",
        null=True,
        blank=True,
    )

    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-generated_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["employee", "payroll_run"],
                name="unique_employee_payslip",
            )
        ]

        indexes = [
            models.Index(fields=["employee"]),
            models.Index(fields=["generated_at"]),
        ]

    def __str__(self):
        return f"{self.employee} - {self.payroll_run}"