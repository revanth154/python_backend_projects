from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class EmployeeQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def in_department(self, department_name):
        return self.filter(department__name=department_name)

    def search(self, term):
        return self.filter(
            models.Q(first_name__icontains=term)
            | models.Q(last_name__icontains=term)
            | models.Q(email__icontains=term)
            | models.Q(employee_id__icontains=term)
        )

    def managers(self):
        return self.filter(is_manager=True)


class EmployeeManager(models.Manager):
    def get_queryset(self):
        return EmployeeQuerySet(self.model, using=self._db)

    def active(self):
        return self.get_queryset().active()

    def search(self, term):
        return self.get_queryset().search(term)

    def in_department(self, department_name):
        return self.get_queryset().in_department(department_name)

    def managers(self):
        return self.get_queryset().managers()

    def create_employee(self, **kwargs):
        """Custom manager method used by services / tests."""
        employee = self.model(**kwargs)
        employee.full_clean()
        employee.save(using=self._db)
        return employee


def validate_joining_date(value):
    if value > date.today():
        raise ValidationError("Joining date cannot be in the future.")


class Employee(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employee_profile",
        null=True, blank=True,
    )
    employee_id = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="employees")
    salary = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    joining_date = models.DateField(validators=[validate_joining_date])
    is_manager = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EmployeeManager()

    class Meta:
        ordering = ["employee_id"]

    def clean(self):
        if self.salary is not None and self.salary < 0:
            raise ValidationError({"salary": "Salary cannot be negative."})
        if self.joining_date and self.joining_date > date.today():
            raise ValidationError({"joining_date": "Joining date cannot be in the future."})

    def __str__(self):
        return f"{self.employee_id} - {self.first_name} {self.last_name}"
