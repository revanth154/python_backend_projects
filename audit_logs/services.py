from audit_logs.models import AuditLog


class AuditService:
    """
    Enterprise Audit Log Service.
    Handles creation of audit log records.
    """

    @staticmethod
    def create_log(
        user,
        action,
        module,
        description,
    ):
        """
        Create an audit log entry.
        """

        return AuditLog.objects.create(
            user_email=user.email,
            action=action,
            module=module,
            description=description,
        )