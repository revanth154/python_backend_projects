from django.conf import settings
from django.db import models

from employees.models import Employee


def upload_path(instance, filename):
    return f"documents/{instance.employee.employee_id}/{filename}"


class Document(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="documents")
    file = models.FileField(upload_to=upload_path)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    description = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.employee.employee_id} - {self.file.name}"
