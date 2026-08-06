from django.contrib import admin
from .models import Department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "code",
        "manager",
        "created_at",
    )

    search_fields = (
        "name",
        "code",
        "manager",
    )

    list_filter = (
        "created_at",
    )

    ordering = (
        "name",
    )