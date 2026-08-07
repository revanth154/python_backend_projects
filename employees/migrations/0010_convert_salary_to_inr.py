"""
Data migration: Convert all salary/net_salary values from USD to INR.
Conversion rate: 1 USD = 40 INR.
One-time data-only migration with a reversible operation.
"""
from django.db import migrations


def convert_usd_to_inr(apps, schema_editor):
    """Multiply every Employee.salary and Payroll.net_salary by 40."""
    Employee = apps.get_model('employees', 'Employee')
    Payroll = apps.get_model('payroll', 'Payroll')

    # Use queryset update for atomic bulk conversion (bypasses full_clean signals)
    Employee.objects.update(salary=models_expr_multiply('salary', 40, apps, schema_editor))
    Payroll.objects.update(net_salary=models_expr_multiply('net_salary', 40, apps, schema_editor))


def models_expr_multiply(field, factor, apps, schema_editor):
    from django.db.models import F, ExpressionWrapper, DecimalField
    return ExpressionWrapper(F(field) * factor, output_field=DecimalField())


def convert_usd_to_inr_safe(apps, schema_editor):
    from django.db.models import F, ExpressionWrapper, DecimalField
    Employee = apps.get_model('employees', 'Employee')
    Payroll = apps.get_model('payroll', 'Payroll')

    Employee.objects.all().update(
        salary=ExpressionWrapper(F('salary') * 40, output_field=DecimalField(max_digits=12, decimal_places=2))
    )
    Payroll.objects.all().update(
        net_salary=ExpressionWrapper(F('net_salary') * 40, output_field=DecimalField(max_digits=12, decimal_places=2))
    )


def revert_inr_to_usd(apps, schema_editor):
    """Reverse: divide every salary/net_salary by 40."""
    from django.db.models import F, ExpressionWrapper, DecimalField
    Employee = apps.get_model('employees', 'Employee')
    Payroll = apps.get_model('payroll', 'Payroll')

    Employee.objects.all().update(
        salary=ExpressionWrapper(F('salary') / 40, output_field=DecimalField(max_digits=12, decimal_places=2))
    )
    Payroll.objects.all().update(
        net_salary=ExpressionWrapper(F('net_salary') / 40, output_field=DecimalField(max_digits=12, decimal_places=2))
    )


class Migration(migrations.Migration):

    dependencies = [
        ('employees', '0009_employee_aadhaar_document_employee_pan_document_and_more'),
        ('payroll', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(convert_usd_to_inr_safe, reverse_code=revert_inr_to_usd),
    ]
