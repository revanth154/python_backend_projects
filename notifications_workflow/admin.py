from django.contrib import admin

from .models import (
    ApprovalHistory,
    ApprovalRequest,
    ApprovalStep,
    ApprovalWorkflow,
    Notification,
    NotificationTemplate,
)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "module", "title", "is_read", "created_at")
    list_filter = ("module", "is_read")
    search_fields = ("title", "message", "user__username")


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ("code", "module", "event", "is_active")
    list_filter = ("module", "is_active")
    search_fields = ("code", "event")


class ApprovalStepInline(admin.TabularInline):
    model = ApprovalStep
    extra = 1


@admin.register(ApprovalWorkflow)
class ApprovalWorkflowAdmin(admin.ModelAdmin):
    list_display = ("name", "module", "is_active", "total_steps")
    list_filter = ("module", "is_active")
    inlines = [ApprovalStepInline]


@admin.register(ApprovalStep)
class ApprovalStepAdmin(admin.ModelAdmin):
    list_display = ("workflow", "step_order", "step_name", "approver_role", "approver_user")
    list_filter = ("workflow",)


@admin.register(ApprovalRequest)
class ApprovalRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "module", "reference_type", "reference_id", "status", "current_step", "created_at")
    list_filter = ("module", "status")
    search_fields = ("reference_type", "reference_id")


@admin.register(ApprovalHistory)
class ApprovalHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "step", "action", "acted_by", "acted_at")
    list_filter = ("action",)

    def has_change_permission(self, request, obj=None):
        # History is immutable — view only.
        return False

    def has_delete_permission(self, request, obj=None):
        return False
