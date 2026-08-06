from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "employee",
        "recipient",
        "notification_type",
        "title",
        "is_read",
        "email_sent",
        "created_at",
    )
    list_filter = ("notification_type", "is_read", "email_sent")
    search_fields = ("title", "message", "employee__employee_id")
