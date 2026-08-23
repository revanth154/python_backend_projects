from django.db import models


class Employee(models.Model):
    employee_code = models.CharField(max_length=20, unique=True)
    user = models.OneToOneField('authentication.User', on_delete=models.CASCADE, related_name='employee_profile')
    department = models.ForeignKey('departments.Department', on_delete=models.SET_NULL, null=True, related_name='employees')
    designation = models.CharField(max_length=100)
    date_of_joining = models.DateField()
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    employment_status = models.CharField(max_length=20, choices=[('ACTIVE','Active'),('INACTIVE','Inactive'),('TERMINATED','Terminated')], default='ACTIVE')
    manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date_of_joining', 'employee_code']
        
        indexes = [models.Index(fields=["department"]), models.Index(fields=["employment_status"])]

    def __str__(self):
        return str(self.employee_code)
