from django.db import models


class Attendance(models.Model):
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField()
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=[('PRESENT','Present'),('ABSENT','Absent'),('HALF_DAY','Half Day'),('ON_LEAVE','On Leave')], default='PRESENT')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date']
        unique_together = ('employee', 'date')
        indexes = [models.Index(fields=["status"]), models.Index(fields=["employee"]), models.Index(fields=["date"])]

    def __str__(self):
        return str(self.employee)
