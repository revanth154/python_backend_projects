from django.db import models
from api.validators import validate_positive_salary


class Payroll(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        GENERATED = 'generated', 'Generated'
        PAID = 'paid', 'Paid'

    employee = models.ForeignKey('employees.Employee', on_delete=models.CASCADE, related_name='payrolls')
    month = models.PositiveSmallIntegerField()
    year = models.PositiveIntegerField()
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, validators=[validate_positive_salary])
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.GENERATED)
    generated_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-year', '-month']
        constraints = [
            models.UniqueConstraint(fields=['employee', 'month', 'year'], name='one_payroll_per_month')
        ]

    def save(self, *args, **kwargs):
        self.net_salary = (self.basic_salary or 0) + (self.allowances or 0) - (self.deductions or 0)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee.employee_id} - {self.month}/{self.year}"
