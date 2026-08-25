from rest_framework import serializers
from .models import PayrollRun, Payslip


class PayslipSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payslip
        fields = ["id", "employee", "gross_pay", "deductions", "overtime_pay", "net_pay"]
        read_only_fields = fields


class PayrollRunSerializer(serializers.ModelSerializer):
    payslips = PayslipSerializer(many=True, read_only=True)

    class Meta:
        model = PayrollRun
        fields = ["id", "period_start", "period_end", "status", "payslips"]
        read_only_fields = fields


class RunPayrollSerializer(serializers.Serializer):
    period_start = serializers.DateField()
    period_end = serializers.DateField()
    department_id = serializers.IntegerField(required=False, allow_null=True)
