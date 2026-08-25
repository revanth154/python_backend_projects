from django.db import models


class PayrollProfile(models.Model):
    """Per-employee payroll configuration — split out from Employee so
    Payroll owns its own schema instead of Employee having payroll-specific
    columns bolted on (the pre-refactor state)."""
    employee = models.OneToOneField("employee.Employee", on_delete=models.CASCADE, related_name="payroll_profile")
    tax_id = models.CharField(max_length=40, blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    pay_frequency = models.CharField(max_length=20, default="monthly")


class PayrollRun(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        FINALIZED = "finalized", "Finalized"
        PAID = "paid", "Paid"

    period_start = models.DateField()
    period_end = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("period_start", "period_end")


class Payslip(models.Model):
    payroll_run = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey("employee.Employee", on_delete=models.CASCADE, related_name="payslips")
    gross_pay = models.DecimalField(max_digits=12, decimal_places=2)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    overtime_pay = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_pay = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        unique_together = ("payroll_run", "employee")
