from django.db import models


class LeaveRequest(models.Model):
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=20, choices=[('CASUAL','Casual'),('SICK','Sick'),('EARNED','Earned'),('UNPAID','Unpaid')])
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=[('PENDING','Pending'),('APPROVED','Approved'),('REJECTED','Rejected')], default='PENDING')
    approved_by = models.ForeignKey('employees.Employee', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_leaves')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date']
        
        indexes = [models.Index(fields=["status"]), models.Index(fields=["leave_type"]), models.Index(fields=["employee"])]

    def __str__(self):
        return str(self.employee)
