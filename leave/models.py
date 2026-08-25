"""
BEFORE: `LeaveRequest.save()` was overridden to auto-calculate `days_count`,
auto-deduct from balance on approval, and auto-notify the manager — meaning
saving a LeaveRequest from the admin, from a test, or from a bulk script
each triggered side effects inconsistently (admin saves didn't send the
Slack notification, for example, because the signal was registered in
apps.py in a way that raced with fixture loading).

AFTER: models hold state only. All transitions go through LeaveService.
"""
from django.db import models


class LeaveType(models.Model):
    name = models.CharField(max_length=60, unique=True)
    annual_quota_days = models.PositiveSmallIntegerField(default=0)
    is_paid = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class LeaveBalance(models.Model):
    employee = models.ForeignKey("employee.Employee", on_delete=models.CASCADE, related_name="leave_balances")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.CASCADE)
    year = models.PositiveSmallIntegerField()
    allocated_days = models.DecimalField(max_digits=5, decimal_places=1)
    used_days = models.DecimalField(max_digits=5, decimal_places=1, default=0)

    class Meta:
        unique_together = ("employee", "leave_type", "year")

    @property
    def remaining_days(self):
        return self.allocated_days - self.used_days


class LeaveRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey("employee.Employee", on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT)
    start_date = models.DateField()
    end_date = models.DateField()
    days_count = models.DecimalField(max_digits=5, decimal_places=1)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    approved_by = models.ForeignKey("employee.Employee", null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_leaves")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["employee", "status"])]
