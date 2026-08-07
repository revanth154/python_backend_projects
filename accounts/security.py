from .models import SecurityLog

def get_client_ip(request):
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def log_security_event(user, ip_address, action, status, details=None):
    SecurityLog.objects.create(
        user=user,
        ip_address=ip_address,
        action=action,
        status=status,
        details=details
    )
