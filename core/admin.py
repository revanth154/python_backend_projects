from django.contrib import admin

from core.models import (
    Asset,
    AssetAssignment,
    Attendance,
    AuditLog,
    Department,
    Employee,
    LeaveRequest,
    Payroll,
)

admin.site.register(Department)
admin.site.register(Employee)
admin.site.register(Attendance)
admin.site.register(LeaveRequest)
admin.site.register(Payroll)
admin.site.register(Asset)
admin.site.register(AssetAssignment)
admin.site.register(AuditLog)
