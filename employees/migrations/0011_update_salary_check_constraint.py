"""
Schema migration: Update salary CheckConstraint from >= 10000 (USD) to >= 400000 (INR).
1 USD = 40 INR => 10,000 USD = 400,000 INR.
Depends on 0010 data migration so all existing values are already converted first.
"""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('employees', '0010_convert_salary_to_inr'),
    ]

    operations = [
        # Remove the old USD-based constraint
        migrations.RemoveConstraint(
            model_name='employee',
            name='salary_check',
        ),
        # Add the new INR-based constraint
        migrations.AddConstraint(
            model_name='employee',
            constraint=models.CheckConstraint(
                condition=models.Q(salary__gte=400000),
                name='salary_check',
            ),
        ),
    ]
