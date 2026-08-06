from django.contrib import admin

from .models import LeaveType, LeaveBalance, LeaveRequest, AuditLog, Notification


@admin.register(LeaveType)
class LeaveTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'annual_quota', 'is_paid', 'is_active')
    search_fields = ('name', 'code')
    list_filter = ('is_paid', 'is_active')


@admin.register(LeaveBalance)
class LeaveBalanceAdmin(admin.ModelAdmin):
    list_display = ('employee', 'leave_type', 'year', 'allocated_days', 'used_days', 'remaining_days')
    list_filter = ('leave_type', 'year')
    search_fields = ('employee__employee_code',)


class AuditLogInline(admin.TabularInline):
    model = AuditLog
    extra = 0
    readonly_fields = ('action', 'performed_by', 'remarks', 'timestamp')


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'employee', 'leave_type', 'start_date', 'end_date', 'total_days', 'status', 'applied_at',
    )
    list_filter = ('status', 'leave_type')
    search_fields = ('employee__employee_code',)
    inlines = [AuditLogInline]


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('leave_request', 'action', 'performed_by', 'timestamp')
    list_filter = ('action',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'message', 'is_read', 'created_at')
    list_filter = ('is_read',)
