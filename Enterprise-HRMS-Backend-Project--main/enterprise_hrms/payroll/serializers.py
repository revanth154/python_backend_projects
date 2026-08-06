from rest_framework import serializers
from .models import Payroll


class PayrollSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.full_name', read_only=True)
    net_salary = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Payroll
        fields = [
            'id', 'employee', 'employee_name', 'month', 'year',
            'basic_salary', 'allowances', 'deductions', 'net_salary',
            'status', 'generated_at', 'updated_at',
        ]
        read_only_fields = ['id', 'net_salary', 'generated_at', 'updated_at']

    def validate_basic_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError("Basic salary must be greater than 0.")
        return value

    def validate(self, attrs):
        employee = attrs.get('employee', getattr(self.instance, 'employee', None))
        month = attrs.get('month', getattr(self.instance, 'month', None))
        year = attrs.get('year', getattr(self.instance, 'year', None))
        qs = Payroll.objects.filter(employee=employee, month=month, year=year)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Payroll for this employee/month/year already exists.")
        return attrs
