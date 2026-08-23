from django.db import models


class PerformanceReview(models.Model):
    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='performance_reviews')
    reviewer = models.ForeignKey('employees.Employee', on_delete=models.SET_NULL, null=True, related_name='reviews_given')
    review_period = models.CharField(max_length=50)
    rating = models.PositiveSmallIntegerField()
    comments = models.TextField(blank=True)
    reviewed_on = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['reviewed_on']
        
        indexes = [models.Index(fields=["rating"]), models.Index(fields=["employee"])]

    def __str__(self):
        return str(self.employee)
