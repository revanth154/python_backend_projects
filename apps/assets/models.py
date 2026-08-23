from django.db import models


class Asset(models.Model):
    asset_code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=50)
    assigned_to = models.ForeignKey('employees.Employee', on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_assets')
    status = models.CharField(max_length=20, choices=[('AVAILABLE','Available'),('ASSIGNED','Assigned'),('MAINTENANCE','Maintenance'),('RETIRED','Retired')], default='AVAILABLE')
    purchase_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['purchase_date']
        
        indexes = [models.Index(fields=["status"]), models.Index(fields=["category"]), models.Index(fields=["assigned_to"])]

    def __str__(self):
        return str(self.name)
