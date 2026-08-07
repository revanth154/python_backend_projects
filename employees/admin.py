import csv
from django.contrib import admin
from django.http import HttpResponse
from .models import Employee, Skill, EmployeeProfile, BlockedIP
from accounts.models import User

class EmployeeProfileInline(admin.StackedInline):
    model = EmployeeProfile
    can_delete = False
    verbose_name_plural = 'Profile'


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        'employee_id',
        'first_name',
        'last_name',
        'email',
        'salary',
        'department',
        'status',
        'joining_date',
    )

    search_fields = (
        'employee_id',
        'first_name',
        'last_name',
        'email',
    )

    list_filter = (
        'department',
        'status',
        'designation',
        'joining_date',
    )

    date_hierarchy = 'joining_date'
    inlines = [EmployeeProfileInline]
    filter_horizontal = ('skills',)
    actions = ['activate_employees', 'deactivate_employees', 'export_as_csv']

    def get_readonly_fields(self, request, obj=None):
        if obj:  # editing an existing employee
            return self.readonly_fields + ('employee_id',)
        return self.readonly_fields

    @admin.action(description="Mark selected employees as Active")
    def activate_employees(self, request, queryset):
        updated = queryset.update(status='active')
        emp_ids = queryset.values_list('employee_id', flat=True)
        User.objects.filter(employee_id__in=emp_ids).update(is_active=True)
        self.message_user(request, f"{updated} employee(s) and their portal user account(s) successfully activated.")

    @admin.action(description="Mark selected employees as Inactive")
    def deactivate_employees(self, request, queryset):
        updated = queryset.update(status='inactive')
        emp_ids = queryset.values_list('employee_id', flat=True)
        User.objects.filter(employee_id__in=emp_ids).update(is_active=False)
        self.message_user(request, f"{updated} employee(s) and their portal user account(s) successfully deactivated.")

    @admin.action(description="Export selected employees to CSV")
    def export_as_csv(self, request, queryset):
        meta = self.model._meta
        field_names = [field.name for field in meta.fields]
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename={meta.object_name}_export.csv'
        writer = csv.writer(response)
        
        writer.writerow(field_names)
        for obj in queryset:
            writer.writerow([getattr(obj, field) for field in field_names])
            
        return response


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ('employee', 'birth_date', 'emergency_contact', 'blood_group')
    search_fields = ('employee__first_name', 'employee__employee_id')


@admin.register(BlockedIP)
class BlockedIPAdmin(admin.ModelAdmin):
    list_display = ('ip_address', 'reason', 'created_at')
    search_fields = ('ip_address', 'reason')
    list_filter = ('created_at',)
