import os
import json
import logging
from django.db.models.signals import pre_save, post_save, pre_delete
from django.dispatch import receiver
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from audit_logs.models import AuditLog
from company_portal.middleware import get_current_user, get_current_ip, get_current_request
from .models import Employee, EmployeeProfile
from company_portal.tasks.email_tasks import send_welcome_email

logger = logging.getLogger('company_portal')

@receiver(pre_save, sender=Employee)
def track_employee_pre_save(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = Employee.objects.get(pk=instance.pk)
            instance._old_salary = old_instance.salary
            instance._old_department = old_instance.department
        except Employee.DoesNotExist:
            instance._old_salary = None
            instance._old_department = None
    else:
        instance._old_salary = None
        instance._old_department = None

@receiver(post_save, sender=Employee)
def handle_employee_post_save(sender, instance, created, **kwargs):
    user = get_current_user()
    ip = get_current_ip()
    request = get_current_request()
    request_method = request.method if request else 'SYSTEM'

    if created:
        # Create EmployeeProfile
        EmployeeProfile.objects.get_or_create(employee=instance)
        
        # Log Creation
        details = f"Employee {instance.first_name} {instance.last_name} ({instance.employee_id}) created. Joining Date: {instance.joining_date}."
        AuditLog.objects.create(
            user=user,
            action="CREATE",
            module="Employees",
            object_id=instance.employee_id,
            ip_address=ip,
            request_method=request_method,
            details=details
        )
        
        # Trigger welcome notification via Celery
        try:
            send_welcome_email.delay(instance.employee_id)
            logger.info(f"Queued welcome email for employee: {instance.employee_id}")
        except Exception as e:
            logger.error(f"Failed to queue welcome email: {e}")
            
    else:
        # Check for updates in salary or department
        old_salary = getattr(instance, '_old_salary', None)
        old_dept = getattr(instance, '_old_department', None)
        
        changes = []
        if old_salary is not None and old_salary != instance.salary:
            changes.append(f"Salary changed from {old_salary} to {instance.salary}")
        if old_dept is not None and old_dept != instance.department:
            changes.append(f"Department changed from '{old_dept.name}' to '{instance.department.name}'")
            
        if changes:
            details = "Updated Employee: " + ", ".join(changes)
            AuditLog.objects.create(
                user=user,
                action="UPDATE",
                module="Employees",
                object_id=instance.employee_id,
                ip_address=ip,
                request_method=request_method,
                details=details
            )

@receiver(pre_delete, sender=Employee)
def handle_employee_pre_delete(sender, instance, **kwargs):
    user = get_current_user()
    ip = get_current_ip()
    request = get_current_request()
    request_method = request.method if request else 'SYSTEM'
    
    # 1. Archive employee data
    data = {
        'employee_id': instance.employee_id,
        'first_name': instance.first_name,
        'last_name': instance.last_name,
        'email': instance.email,
        'phone': instance.phone,
        'salary': str(instance.salary) if instance.salary else None,
        'joining_date': str(instance.joining_date) if instance.joining_date else None,
        'designation': instance.designation,
        'department': instance.department.name if instance.department else None,
        'status': instance.status,
    }
    
    archive_dir = os.path.join(settings.BASE_DIR, 'logs', 'archive')
    os.makedirs(archive_dir, exist_ok=True)
    archive_file = os.path.join(archive_dir, f"employee_{instance.employee_id}.json")
    try:
        with open(archive_file, 'w') as f:
            json.dump(data, f, cls=DjangoJSONEncoder, indent=4)
        logger.info(f"Archived employee {instance.employee_id} data to {archive_file}")
    except Exception as e:
        logger.error(f"Failed to archive employee data: {e}")
        
    # 2. Create delete log
    details = f"Archived and Deleted Employee ID: {instance.employee_id}, Name: {instance.first_name} {instance.last_name}"
    AuditLog.objects.create(
        user=user,
        action="DELETE",
        module="Employees",
        object_id=instance.employee_id,
        ip_address=ip,
        request_method=request_method,
        details=details
    )
