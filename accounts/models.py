from django.conf import settings
from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Employee(models.Model):
    """
    Minimal Employee model referenced throughout leave_management.
    In a real HRMS this would live in its own app; kept here so the
    leave_management module is self-contained and runnable.
    """

    class Role(models.TextChoices):
        EMPLOYEE = 'EMPLOYEE', 'Employee'
        MANAGER = 'MANAGER', 'Manager'
        HR = 'HR', 'HR'
        ADMIN = 'ADMIN', 'Admin'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='employee_profile'
    )
    employee_code = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees'
    )
    manager = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='team_members'
    )
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYEE)
    designation = models.CharField(max_length=100, blank=True)
    date_joined = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['employee_code']

    def __str__(self):
        return f'{self.employee_code} - {self.user.get_full_name() or self.user.username}'

    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER

    @property
    def is_hr(self):
        return self.role == self.Role.HR

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN
