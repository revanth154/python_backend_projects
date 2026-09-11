from django.contrib import admin

from .models import Department, Employee


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "role", "department", "manager", "designation", "is_active")
    list_filter = ("role", "department", "is_active")
    search_fields = ("name", "user__username")
    autocomplete_fields = ("manager", "department")
