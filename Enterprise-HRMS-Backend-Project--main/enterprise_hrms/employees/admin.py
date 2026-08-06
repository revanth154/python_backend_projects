from django.contrib import admin
from .models import Employee


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('employee_id', 'first_name', 'last_name', 'department', 'designation', 'status')
    search_fields = ('employee_id', 'first_name', 'last_name', 'email', 'phone')
    list_filter = ('department', 'status', 'gender')
