from rest_framework import serializers

from .models import (
    Payroll,
    SalaryStructure,
    PayrollRun,
    Payslip,
)


class PayrollSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.first_name",
        read_only=True,
    )

    class Meta:
        model = Payroll
        fields = [
            "id",
            "employee",
            "employee_name",
            "month",
            "year",
            "basic_salary",
            "allowances",
            "deductions",
            "net_salary",
            "generated_at",
        ]
        read_only_fields = [
            "net_salary",
            "generated_at",
        ]

    def validate_basic_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Basic salary must be greater than zero."
            )
        return value


class SalaryStructureSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.first_name",
        read_only=True,
    )

    class Meta:
        model = SalaryStructure
        fields = "__all__"
        read_only_fields = (
            "created_at",
            "updated_at",
        )

    def validate_basic_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Basic salary must be greater than zero."
            )
        return value


class PayrollRunSerializer(serializers.ModelSerializer):
    processed_by_name = serializers.CharField(
        source="processed_by.first_name",
        read_only=True,
    )

    approved_by_name = serializers.CharField(
        source="approved_by.first_name",
        read_only=True,
    )

    class Meta:
        model = PayrollRun
        fields = "__all__"
        read_only_fields = (
            "processed_at",
            "approved_at",
            "created_at",
        )

    def validate(self, attrs):
        month = attrs.get("payroll_month")
        year = attrs.get("payroll_year")

        if PayrollRun.objects.filter(
            payroll_month=month,
            payroll_year=year
        ).exists():
            raise serializers.ValidationError(
                "Payroll run already exists for this month."
            )

        return attrs


class PayslipSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(
        source="employee.first_name",
        read_only=True,
    )

    class Meta:
        model = Payslip
        fields = "__all__"
        read_only_fields = (
            "generated_at",
        )

    def validate_net_salary(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Net salary cannot be negative."
            )

        return value