from django.db import models
from typing import TYPE_CHECKING
from .validators import (
    validate_salary_not_negative, 
    validate_joining_date_not_in_future,
    validate_image_5mb,
    validate_pdf_5mb
)
from accounts.validators import validate_profile_image_file


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name


class EmployeeQuerySet(models.QuerySet):
    def active(self) -> 'EmployeeQuerySet':
        return self.filter(status='active')

    def inactive(self) -> 'EmployeeQuerySet':
        return self.filter(status='inactive')

    def engineering(self) -> 'EmployeeQuerySet':
        return self.filter(department__name='Engineering')

    def high_salary(self) -> 'EmployeeQuerySet':
        return self.filter(salary__gt=2000000)


class EmployeeManager(models.Manager):
    def get_queryset(self) -> 'EmployeeQuerySet':
        return EmployeeQuerySet(self.model, using=self._db)

    def active(self) -> 'EmployeeQuerySet':
        return self.get_queryset().active()

    def inactive(self) -> 'EmployeeQuerySet':
        return self.get_queryset().inactive()

    def engineering(self) -> 'EmployeeQuerySet':
        return self.get_queryset().engineering()

    def high_salary(self) -> 'EmployeeQuerySet':
        return self.get_queryset().high_salary()

    def active_employees(self) -> 'EmployeeQuerySet':
        return self.active()

    def inactive_employees(self) -> 'EmployeeQuerySet':
        return self.inactive()

    def highest_salary(self) -> 'Employee | None':
        return self.order_by('-salary').first()

    def new_joiners(self) -> 'EmployeeQuerySet':
        import datetime
        today = datetime.date.today()
        return self.get_queryset().filter(joining_date__year=today.year, joining_date__month=today.month)


class Employee(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
    ]

    employee_id = models.CharField(max_length=20, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15)
    salary = models.DecimalField(max_digits=10, decimal_places=2, validators=[validate_salary_not_negative])
    joining_date = models.DateField(validators=[validate_joining_date_not_in_future])
    designation = models.CharField(max_length=100)
    department = models.ForeignKey(
        'departments.Department',
        on_delete=models.CASCADE
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    profile_image = models.ImageField(upload_to='employees/', null=True, blank=True, validators=[validate_profile_image_file])
    profile_photo = models.ImageField(upload_to='employees/', null=True, blank=True, validators=[validate_image_5mb])
    resume = models.FileField(upload_to='documents/', null=True, blank=True, validators=[validate_pdf_5mb])
    aadhaar_document = models.FileField(upload_to='documents/', null=True, blank=True, validators=[validate_pdf_5mb])
    pan_document = models.FileField(upload_to='documents/', null=True, blank=True, validators=[validate_pdf_5mb])
    skills = models.ManyToManyField(Skill, related_name='employees', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EmployeeManager()

    if TYPE_CHECKING:
        from typing import ClassVar
        objects: ClassVar[EmployeeManager]
        profile: 'EmployeeProfile'



    def clean(self):
        from django.core.exceptions import ValidationError
        import datetime
        super().clean()
        if self.salary is not None and self.salary < 400000:
            raise ValidationError({'salary': 'Salary must be at least INR 400,000.'})
        if self.joining_date and self.joining_date > datetime.date.today():
            raise ValidationError({'joining_date': 'Joining date cannot be in the future.'})
        if self.pk:
            try:
                orig = Employee.objects.get(pk=self.pk)
                if orig.employee_id != self.employee_id:
                    raise ValidationError({'employee_id': 'Employee ID cannot be changed after creation.'})
            except Employee.DoesNotExist:
                pass

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(salary__gte=400000),
                name='salary_check'
            )
        ]
        indexes = [
            models.Index(fields=['joining_date'], name='idx_employee_joining_date'),
            models.Index(fields=['salary'], name='idx_employee_salary'),
            models.Index(fields=['department', 'salary'], name='idx_department_salary'),
            models.Index(fields=['status'], name='idx_employee_status'),
        ]

    def __str__(self):
        return self.first_name


class EmployeeProfile(models.Model):
    employee = models.OneToOneField(
        Employee,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    address = models.TextField(blank=True, null=True)
    birth_date = models.DateField(blank=True, null=True)
    emergency_contact = models.CharField(max_length=100, blank=True, null=True)
    blood_group = models.CharField(max_length=10, blank=True, null=True)
    photo = models.ImageField(upload_to='employee_profiles/', blank=True, null=True, validators=[validate_profile_image_file])
    skills = models.ManyToManyField(Skill, related_name='employee_profiles', blank=True)
    bio = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.employee.first_name}'s Profile"


class BlockedIP(models.Model):
    ip_address = models.GenericIPAddressField(unique=True)
    reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Blocked IP"
        verbose_name_plural = "Blocked IPs"

    def __str__(self):
        return f"{self.ip_address} (Reason: {self.reason or 'None'})"

