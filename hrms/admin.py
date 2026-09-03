from django.contrib import admin

from .models import (
    Department, Employee, Attendance, Leave, Payroll, Performance,
    Project, Task, Asset, AssetAssignment, AuditLog,
)

admin.site.register(Department)
admin.site.register(Employee)
admin.site.register(Attendance)
admin.site.register(Leave)
admin.site.register(Payroll)
admin.site.register(Performance)
admin.site.register(Project)
admin.site.register(Task)
admin.site.register(Asset)
admin.site.register(AssetAssignment)
admin.site.register(AuditLog)
