from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=150)
    department = models.ForeignKey('departments.Department', on_delete=models.SET_NULL, null=True, related_name='projects')
    manager = models.ForeignKey('employees.Employee', on_delete=models.SET_NULL, null=True, related_name='managed_projects')
    members = models.ManyToManyField('employees.Employee', related_name='projects', blank=True)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=[('PLANNED','Planned'),('ACTIVE','Active'),('ON_HOLD','On Hold'),('COMPLETED','Completed')], default='PLANNED')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date']
        
        indexes = [models.Index(fields=["status"]), models.Index(fields=["department"]), models.Index(fields=["manager"])]

    def __str__(self):
        return str(self.name)
