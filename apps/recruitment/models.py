from django.db import models


class JobApplication(models.Model):
    job_title = models.CharField(max_length=150)
    department = models.ForeignKey('departments.Department', on_delete=models.SET_NULL, null=True, related_name='job_applications')
    candidate_name = models.CharField(max_length=150)
    candidate_email = models.EmailField()
    resume = models.FileField(upload_to='resumes/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=[('APPLIED','Applied'),('SHORTLISTED','Shortlisted'),('INTERVIEW','Interview'),('OFFERED','Offered'),('REJECTED','Rejected'),('HIRED','Hired')], default='APPLIED')
    applied_on = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['applied_on']
        
        indexes = [models.Index(fields=["status"]), models.Index(fields=["department"])]

    def __str__(self):
        return str(self.job_title)
