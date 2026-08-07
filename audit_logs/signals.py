from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.signals import user_logged_in, user_logged_out
from departments.models import Department
from audit_logs.models import AuditLog
from company_portal.middleware import get_current_user, get_current_ip, get_current_request

@receiver(post_save, sender=Department)
def log_department_save(sender, instance, created, **kwargs):
    if created:
        user = get_current_user()
        ip = get_current_ip()
        request = get_current_request()
        request_method = request.method if request else 'SYSTEM'
        
        AuditLog.objects.create(
            user=user,
            action="CREATE",
            module="Departments",
            object_id=str(instance.id),
            ip_address=ip,
            request_method=request_method,
            details=f"Department '{instance.name}' created. Description: {instance.description}."
        )

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    ip = None
    request_method = 'POST'
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
        request_method = request.method
        
    AuditLog.objects.create(
        user=user,
        action="LOGIN",
        module="Auth",
        object_id=str(user.id),
        ip_address=ip,
        request_method=request_method,
        details=f"User {user.email} logged in successfully."
    )

@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    ip = None
    request_method = 'POST'
    if request:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
        request_method = request.method
        
    AuditLog.objects.create(
        user=user,
        action="LOGOUT",
        module="Auth",
        object_id=str(user.id) if user else None,
        ip_address=ip,
        request_method=request_method,
        details=f"User {user.email if user else 'Unknown'} logged out."
    )
