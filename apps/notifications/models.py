from django.db import models


class Notification(models.Model):
    recipient = models.ForeignKey('authentication.User', on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_on = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_on']
        
        indexes = [models.Index(fields=["is_read"]), models.Index(fields=["recipient"])]

    def __str__(self):
        return str(self.recipient)
