from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from accounts.models import Employee


class LeaveType(models.Model):
    """Module 1: LeaveType Model"""

    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True, help_text='Short code, e.g. CL, SL, EL, WFH')
    annual_quota = models.PositiveIntegerField(help_text='Default number of days allocated per year')
    is_paid = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class LeaveBalance(models.Model):
    """Module 1: LeaveBalance Model"""

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leave_balances')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE, related_name='balances')
    allocated_days = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    used_days = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    remaining_days = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    year = models.PositiveIntegerField(default=timezone.now().year)

    class Meta:
        unique_together = ('employee', 'leave_type', 'year')
        ordering = ['-year', 'leave_type__name']

    def __str__(self):
        return f'{self.employee.employee_code} - {self.leave_type.code} - {self.year}'

    def recalculate_remaining(self, save=True):
        self.remaining_days = self.allocated_days - self.used_days
        if save:
            self.save(update_fields=['remaining_days'])
        return self.remaining_days

    def save(self, *args, **kwargs):
        # keep remaining_days consistent whenever allocated/used change
        self.remaining_days = self.allocated_days - self.used_days
        super().save(*args, **kwargs)


class LeaveRequest(models.Model):
    """Module 1: LeaveRequest Model"""

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        MANAGER_APPROVED = 'MANAGER_APPROVED', 'Manager Approved'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        CANCELLED = 'CANCELLED', 'Cancelled'

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name='requests')
    start_date = models.DateField()
    end_date = models.DateField()
    total_days = models.DecimalField(max_digits=6, decimal_places=1)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    manager_comments = models.TextField(blank=True)
    hr_comments = models.TextField(blank=True)
    manager_approved_by = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='manager_approvals'
    )
    hr_approved_by = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name='hr_approvals'
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-applied_at']

    def __str__(self):
        return f'{self.employee.employee_code} | {self.leave_type.code} | {self.start_date} to {self.end_date}'

    def clean(self):
        if self.end_date < self.start_date:
            raise ValidationError('End date must be greater than or equal to start date.')


class AuditLog(models.Model):
    """Module 10: Audit trail for leave lifecycle events."""

    class Action(models.TextChoices):
        APPLIED = 'APPLIED', 'Leave Applied'
        MANAGER_APPROVED = 'MANAGER_APPROVED', 'Manager Approved'
        HR_APPROVED = 'HR_APPROVED', 'HR Approved'
        REJECTED = 'REJECTED', 'Leave Rejected'
        CANCELLED = 'CANCELLED', 'Leave Cancelled'

    leave_request = models.ForeignKey(LeaveRequest, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=30, choices=Action.choices)
    performed_by = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, related_name='+')
    remarks = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.leave_request_id} - {self.action} @ {self.timestamp}'


class Notification(models.Model):
    """Module 10: Notifications for Employee / Manager / HR."""

    recipient = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='notifications')
    leave_request = models.ForeignKey(
        LeaveRequest, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True
    )
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'To {self.recipient.employee_code}: {self.message[:40]}'
