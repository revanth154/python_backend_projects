from django.db import models
from api.validators import validate_file_extension, validate_file_size


def document_upload_path(instance, filename):
    return f"documents/{instance.employee.employee_id}/{instance.document_type}/{filename}"


class Document(models.Model):
    class DocumentType(models.TextChoices):
        RESUME = 'resume', 'Resume'
        AADHAAR = 'aadhaar', 'Aadhaar'
        PAN = 'pan', 'PAN'
        CERTIFICATE = 'certificate', 'Certificate'
        OTHER = 'other', 'Other'

    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    file = models.FileField(upload_to=document_upload_path, validators=[validate_file_extension, validate_file_size])
    original_filename = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def save(self, *args, **kwargs):
        if self.file and not self.original_filename:
            self.original_filename = self.file.name
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee.employee_id} - {self.document_type}"
