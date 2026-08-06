from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    class ActionType(models.TextChoices):
        LOGIN = 'LOGIN', 'Login'
        LOGOUT = 'LOGOUT', 'Logout'
        EMPLOYEE_CREATED = 'EMPLOYEE_CREATED', 'Employee Created'
        EMPLOYEE_UPDATED = 'EMPLOYEE_UPDATED', 'Employee Updated'
        EMPLOYEE_DELETED = 'EMPLOYEE_DELETED', 'Employee Deleted'
        DEPARTMENT_CREATED = 'DEPARTMENT_CREATED', 'Department Created'
        DEPARTMENT_UPDATED = 'DEPARTMENT_UPDATED', 'Department Updated'
        DEPARTMENT_DELETED = 'DEPARTMENT_DELETED', 'Department Deleted'
        ATTENDANCE_MARKED = 'ATTENDANCE_MARKED', 'Attendance Marked'
        LEAVE_APPLIED = 'LEAVE_APPLIED', 'Leave Applied'
        LEAVE_APPROVAL = 'LEAVE_APPROVAL', 'Leave Approval Action'
        PAYROLL_GENERATED = 'PAYROLL_GENERATED', 'Payroll Generated'
        DOCUMENT_UPLOADED = 'DOCUMENT_UPLOADED', 'Document Uploaded'
        DOCUMENT_DELETED = 'DOCUMENT_DELETED', 'Document Deleted'
        OTHER = 'OTHER', 'Other'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    action = models.CharField(max_length=50, choices=ActionType.choices)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.action} by {self.user} at {self.timestamp}"
