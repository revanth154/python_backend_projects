from django.db import models
from employees.validators import validate_pdf_5mb

class EmployeeDocument(models.Model):
    DOCUMENT_TYPES = [
        ('Resume', 'Resume'),
        ('Aadhaar', 'Aadhaar'),
        ('PAN', 'PAN'),
        ('Degree Certificate', 'Degree Certificate'),
        ('Experience Certificate', 'Experience Certificate'),
        ('Offer Letter', 'Offer Letter'),
    ]
    employee = models.ForeignKey(
        'employees.Employee', 
        on_delete=models.CASCADE, 
        related_name='employee_documents'
    )
    document_name = models.CharField(max_length=255)
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES)
    file = models.FileField(upload_to='documents/', validators=[validate_pdf_5mb])
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee.first_name} - {self.document_name} ({self.document_type})"
