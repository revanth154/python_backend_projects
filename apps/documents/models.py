from django.db import models


class EmployeeDocument(models.Model):
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=[('ID_PROOF','ID Proof'),('OFFER_LETTER','Offer Letter'),('CONTRACT','Contract'),('CERTIFICATE','Certificate'),('OTHER','Other')])
    file = models.FileField(upload_to='documents/')
    uploaded_on = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['uploaded_on']
        
        indexes = [models.Index(fields=["document_type"]), models.Index(fields=["employee"])]

    def __str__(self):
        return str(self.employee)
