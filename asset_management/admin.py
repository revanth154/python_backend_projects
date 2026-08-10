from django.contrib import admin

from .models import (
    Asset,
    AssetAssignment,
    MaintenanceRecord,
    SupportTicket,
    SoftwareLicense,
    AuditLog,
)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("asset_code", "name", "category", "status", "purchase_date", "warranty_expiry_date")
    list_filter = ("category", "status")
    search_fields = ("asset_code", "name", "serial_number")


@admin.register(AssetAssignment)
class AssetAssignmentAdmin(admin.ModelAdmin):
    list_display = ("asset", "employee", "assigned_at", "returned_at")
    list_filter = ("returned_at",)
    search_fields = ("asset__asset_code", "employee__username")


@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ("asset", "scheduled_date", "completed_date", "is_completed")
    list_filter = ("is_completed",)


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ("ticket_number", "subject", "employee", "priority", "status", "assigned_engineer", "created_at")
    list_filter = ("status", "priority", "category")
    search_fields = ("ticket_number", "subject")


@admin.register(SoftwareLicense)
class SoftwareLicenseAdmin(admin.ModelAdmin):
    list_display = ("software_name", "license_key", "vendor", "status", "assigned_employee", "expiry_date")
    list_filter = ("status", "license_type")
    search_fields = ("software_name", "license_key")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "target_type", "target_id", "performed_by", "created_at")
    list_filter = ("action",)
    readonly_fields = [f.name for f in AuditLog._meta.fields]
