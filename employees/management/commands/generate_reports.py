import os
from django.core.management.base import BaseCommand
from django.db.models import Sum, Avg, Min, Max, Count
from django.utils import timezone
from django.conf import settings
from employees.models import Employee
from departments.models import Department

class Command(BaseCommand):
    help = 'Generate monthly HRMS reports for Employee, Department, and Salary summaries.'

    def handle(self, *args, **options):
        # 1. Employee Summary
        total_employees = Employee.objects.count()
        active_employees = Employee.objects.filter(status='active').count()
        inactive_employees = Employee.objects.filter(status='inactive').count()

        # 2. Department Summary
        department_summaries = Employee.objects.values('department__name').annotate(
            count=Count('id')
        ).order_by('-count')

        # 3. Salary Summary
        salary_agg = Employee.objects.aggregate(
            total=Sum('salary'),
            avg=Avg('salary'),
            min=Min('salary'),
            max=Max('salary')
        )
        total_salary = salary_agg['total'] or 0.00
        avg_salary = salary_agg['avg'] or 0.00
        min_salary = salary_agg['min'] or 0.00
        max_salary = salary_agg['max'] or 0.00

        # Build Report Content
        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        report_date = timezone.now().strftime('%B %d, %Y at %I:%M %p')
        
        report_content = f"""ACME CORPORATION HRMS REPORT
Generated on: {report_date}
==================================================

1. EMPLOYEE SUMMARY
--------------------------------------------------
Total Employee Records: {total_employees}
Active Employees:       {active_employees}
Inactive Employees:     {inactive_employees}

2. DEPARTMENT SUMMARY
--------------------------------------------------
"""
        for dept in department_summaries:
            dept_name = dept['department__name'] or 'Unassigned'
            dept_count = dept['count']
            report_content += f"- {dept_name:<25}: {dept_count} employees\n"
        if not department_summaries:
            report_content += "No department records.\n"

        report_content += f"""
3. SALARY SUMMARY
--------------------------------------------------
Total Salary Budget:    INR {total_salary:,.2f}
Average Salary:         INR {avg_salary:,.2f}
Minimum Salary:         INR {min_salary:,.2f}
Maximum Salary:         INR {max_salary:,.2f}
==================================================
"""

        # Save report
        reports_dir = os.path.join(settings.BASE_DIR, 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        report_filename = f"summary_report_{timestamp}.txt"
        report_filepath = os.path.join(reports_dir, report_filename)
        
        with open(report_filepath, 'w') as f:
            f.write(report_content)

        self.stdout.write(self.style.SUCCESS(f"HRMS summaries report generated successfully: {report_filepath}"))
