import os
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
from accounts.models import User
from employees.models import Employee

class Command(BaseCommand):
    help = 'Find users inactive for more than 180 days, mark them inactive, update corresponding employee records, and generate a report.'

    def handle(self, *args, **options):
        cutoff_date = timezone.now() - timedelta(days=180)
        
        # We query Users where last_login < cutoff_date or (last_login IS NULL and date_joined < cutoff_date)
        # and are currently active (is_active = True). Exclude superusers.
        inactive_users = User.objects.filter(
            is_active=True,
            is_superuser=False
        ).filter(
            Q(last_login__lt=cutoff_date) | 
            Q(last_login__isnull=True, date_joined__lt=cutoff_date)
        )
        
        deactivated_count = 0
        deactivated_list = []

        for user in inactive_users:
            user.is_active = False
            user.save()
            
            # Sync employee record if exists
            employee = Employee.objects.filter(employee_id=user.employee_id).first()
            emp_status_updated = "No Employee Record"
            if employee:
                employee.status = 'inactive'
                employee.save()
                emp_status_updated = "Employee Status Updated to Inactive"
                
            deactivated_list.append({
                'email': user.email,
                'employee_id': user.employee_id,
                'last_login': str(user.last_login) if user.last_login else "Never logged in",
                'date_joined': str(user.date_joined),
                'employee_sync': emp_status_updated
            })
            deactivated_count += 1

        # Generate Report Content
        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        report_date = timezone.now().strftime('%B %d, %Y at %I:%M %p')
        
        report_content = f"""DEACTIVATION OF INACTIVE USERS REPORT
Date: {report_date}
Cutoff Date (180 days ago): {cutoff_date.strftime('%B %d, %Y')}
Total Users Deactivated: {deactivated_count}
==================================================

"""
        if deactivated_list:
            for item in deactivated_list:
                report_content += (
                    f"User: {item['email']}\n"
                    f"  Employee ID: {item['employee_id']}\n"
                    f"  Last Login:  {item['last_login']}\n"
                    f"  Date Joined: {item['date_joined']}\n"
                    f"  Sync Status: {item['employee_sync']}\n"
                    f"--------------------------------------------------\n"
                )
        else:
            report_content += "No inactive users found exceeding the 180-day threshold.\n"

        # Save Report
        reports_dir = os.path.join(settings.BASE_DIR, 'reports')
        os.makedirs(reports_dir, exist_ok=True)
        report_filename = f"deactivated_users_report_{timestamp}.txt"
        report_filepath = os.path.join(reports_dir, report_filename)
        
        with open(report_filepath, 'w') as f:
            f.write(report_content)

        self.stdout.write(self.style.SUCCESS(f"Deactivated {deactivated_count} user accounts. Report saved: {report_filepath}"))
