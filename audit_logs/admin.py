from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        "user_email",
        "action",
        "module",
        "created_at",
    )

    search_fields = (
        "user_email",
        "module",
    )

    list_filter = (
        "action",
        "module",
    )

    ordering = (
        "-created_at",
    )