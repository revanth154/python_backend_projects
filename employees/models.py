"""
employees/models.py

Minimal Employee/Department models so the `performance` app is runnable
and testable standalone. Replace with your real HR/employees app in
production - the `performance` app only depends on:
  - a model at settings.PERFORMANCE_EMPLOYEE_MODEL with `manager` and
    `department` relations and a `role` field ("employee"/"manager"/"hr").
  - a model at settings.PERFORMANCE_DEPARTMENT_MODEL with a `name` field.
"""
from django.conf import settings
from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.name


class Employee(models.Model):
    class Role(models.TextChoices):
        EMPLOYEE = "employee", "Employee"
        MANAGER = "manager", "Manager"
        HR = "hr", "HR"
        ADMIN = "admin", "Admin"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employee"
    )
    name = models.CharField(max_length=255)
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees"
    )
    manager = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="direct_reports"
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYEE)

    # Additive fields, useful for Promotion Recommendations / eligibility checks.
    # Safe to remove if you don't want them - nothing in performance/models.py
    # depends on these existing.
    designation = models.CharField(max_length=100, blank=True, default="")
    date_of_joining = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name
