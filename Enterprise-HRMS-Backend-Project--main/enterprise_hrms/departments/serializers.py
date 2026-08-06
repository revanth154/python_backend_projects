from rest_framework import serializers
from .models import Department


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()
    manager_name = serializers.CharField(source='manager.full_name', read_only=True, default=None)

    class Meta:
        model = Department
        fields = [
            'id', 'name', 'code', 'manager', 'manager_name', 'description',
            'employee_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_employee_count(self, obj):
        return obj.employees.count()


class DepartmentStatsSerializer(serializers.ModelSerializer):
    employee_count = serializers.IntegerField()
    active_employee_count = serializers.IntegerField()
    average_salary = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)

    class Meta:
        model = Department
        fields = ['id', 'name', 'code', 'employee_count', 'active_employee_count', 'average_salary']
