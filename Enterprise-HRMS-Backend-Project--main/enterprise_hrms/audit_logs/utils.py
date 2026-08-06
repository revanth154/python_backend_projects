from .models import AuditLog


def log_action(user, action, description="", ip_address=None):
    """Create an audit log entry. Safe to call even if user is anonymous."""
    try:
        AuditLog.objects.create(
            user=user if getattr(user, 'is_authenticated', False) else None,
            action=action,
            description=description,
            ip_address=ip_address,
        )
    except Exception:
        # Auditing must never break the primary request flow.
        pass
