from django.db import models
from django.conf import settings

class GeneratedReport(models.Model):
    REPORT_TYPES = [
        ('employee', 'Employee Report'),
        ('department', 'Department Report'),
        ('salary', 'Salary Report'),
        ('attendance', 'Attendance Report'),
    ]
    FORMAT_CHOICES = [
        ('pdf', 'PDF'),
        ('excel', 'Excel'),
        ('csv', 'CSV'),
    ]
    report_type = models.CharField(max_length=50, choices=REPORT_TYPES)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES)
    file = models.FileField(upload_to='reports/')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_report_type_display()} ({self.format.upper()}) - {self.created_at.strftime('%Y-%m-%d')}"
