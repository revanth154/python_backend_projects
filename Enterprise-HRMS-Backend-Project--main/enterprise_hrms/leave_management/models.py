from django.db import models
from django.core.exceptions import ValidationError


class LeaveRequest(models.Model):
    class LeaveType(models.TextChoices):
        SICK = 'sick', 'Sick Leave'
        CASUAL = 'casual', 'Casual Leave'
        EARNED = 'earned', 'Earned Leave'
        MATERNITY = 'maternity', 'Maternity Leave'
        PATERNITY = 'paternity', 'Paternity Leave'
        UNPAID = 'unpaid', 'Unpaid Leave'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        MANAGER_APPROVED = 'manager_approved', 'Manager Approved'
        HR_APPROVED = 'hr_approved', 'HR Approved (Final)'
        REJECTED = 'rejected', 'Rejected'

    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=20, choices=LeaveType.choices)
    reason = models.TextField()
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    manager_remarks = models.TextField(blank=True, null=True)
    hr_remarks = models.TextField(blank=True, null=True)
    approved_by_manager = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='manager_approved_leaves'
    )
    approved_by_hr = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='hr_approved_leaves'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self):
        if self.start_date and self.end_date and self.start_date >= self.end_date:
            raise ValidationError("Start date must be before end date.")

    @property
    def total_days(self):
        return (self.end_date - self.start_date).days + 1

    def __str__(self):
        return f"{self.employee.employee_id} - {self.leave_type} - {self.status}"
