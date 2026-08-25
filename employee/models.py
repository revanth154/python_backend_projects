"""
Employee app models.

BEFORE (documented in the report): models carried business logic —
`Employee.calculate_tenure()`, `Employee.can_apply_leave()`, onboarding
side-effects in `save()` overrides, and a `post_save` signal that created
payroll + leave-balance rows and sent a welcome email all in one place.

AFTER: models are kept "dumb" — fields, constraints, and simple derived
properties only. All orchestration (creating related payroll/leave records,
sending emails, notifying managers) moved to EmployeeService.onboard_employee().
"""
from django.db import models
from django.core.validators import MinValueValidator


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


class Designation(models.Model):
    title = models.CharField(max_length=120)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="designations")

    class Meta:
        unique_together = ("title", "department")

    def __str__(self):
        return self.title


class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ON_LEAVE = "on_leave", "On Leave"
        SUSPENDED = "suspended", "Suspended"
        TERMINATED = "terminated", "Terminated"

    employee_code = models.CharField(max_length=20, unique=True, db_index=True)
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="employee_profile")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="employees")
    designation = models.ForeignKey(Designation, on_delete=models.PROTECT, related_name="employees")
    manager = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="direct_reports")
    date_joined = models.DateField()
    date_of_birth = models.DateField(null=True, blank=True)
    base_salary = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["department", "status"]),
        ]

    def __str__(self):
        return f"{self.employee_code} - {self.user.get_full_name()}"

    @property
    def is_active(self) -> bool:
        # Simple derived property — fine to keep on the model.
        # Anything requiring a query (e.g. "has pending leave requests?")
        # belongs in the query layer instead.
        return self.status == self.Status.ACTIVE
