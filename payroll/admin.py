from django.contrib import admin

from .models import (
    Payroll,
    SalaryStructure,
    PayrollRun,
    Payslip,
)


@admin.register(Payroll)
class PayrollAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "month",
        "year",
        "basic_salary",
        "allowances",
        "deductions",
        "net_salary",
        "generated_at",
    )

    list_filter = (
        "year",
        "month",
    )

    search_fields = (
        "employee__employee_id",
        "employee__first_name",
        "employee__last_name",
    )

    ordering = (
        "-year",
        "-month",
    )

    readonly_fields = (
        "generated_at",
    )


@admin.register(SalaryStructure)
class SalaryStructureAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "basic_salary",
        "house_rent_allowance",
        "special_allowance",
        "status",
        "effective_from",
    )

    list_filter = (
        "status",
        "effective_from",
    )

    search_fields = (
        "employee__employee_id",
        "employee__first_name",
        "employee__last_name",
    )

    ordering = (
        "-effective_from",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(PayrollRun)
class PayrollRunAdmin(admin.ModelAdmin):
    list_display = (
        "payroll_month",
        "payroll_year",
        "status",
        "processed_by",
        "approved_by",
        "processed_at",
        "approved_at",
    )

    list_filter = (
        "status",
        "payroll_year",
    )

    search_fields = (
        "remarks",
    )

    ordering = (
        "-payroll_year",
        "-payroll_month",
    )

    readonly_fields = (
        "created_at",
    )


@admin.register(Payslip)
class PayslipAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "payroll_run",
        "gross_salary",
        "total_deductions",
        "net_salary",
        "generated_at",
    )

    list_filter = (
        "generated_at",
    )

    search_fields = (
        "employee__employee_id",
        "employee__first_name",
        "employee__last_name",
    )

    ordering = (
        "-generated_at",
    )

    readonly_fields = (
        "generated_at",
    )