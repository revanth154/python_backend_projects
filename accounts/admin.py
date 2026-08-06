from django.contrib import admin

from .models import Department, Employee


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')
    search_fields = ('name', 'code')


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_code', 'user', 'department', 'role', 'manager', 'is_active')
    list_filter = ('role', 'department', 'is_active')
    search_fields = ('employee_code', 'user__username', 'user__first_name', 'user__last_name')
