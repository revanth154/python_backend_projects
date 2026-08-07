from rest_framework import serializers
from django.contrib.auth import get_user_model
from employees.models import Employee
from departments.models import Department
from payroll.models import Payroll
from attendance.models import Attendance
from api.validators import (
    validate_employee_id, 
    validate_phone_digits, 
    validate_salary_not_negative, 
    validate_joining_date_not_in_future
)

User = get_user_model()

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = '__all__'


class EmployeeSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source='department.name', read_only=True)
    
    # Custom fields with validators
    employee_id = serializers.CharField(validators=[validate_employee_id])
    phone = serializers.CharField(validators=[validate_phone_digits])
    
    # Write-only fields so they can be set on creation/update, but are not returned in V1 read responses
    salary = serializers.DecimalField(
        max_digits=10, decimal_places=2, 
        validators=[validate_salary_not_negative], 
        write_only=True, required=False
    )
    joining_date = serializers.DateField(
        validators=[validate_joining_date_not_in_future], 
        write_only=True, required=False
    )

    class Meta:
        model = Employee
        fields = [
            'id', 'employee_id', 'first_name', 'last_name', 'email',
            'phone', 'designation', 'department', 'department_name', 'status',
            'salary', 'joining_date'
        ]

    def validate_email(self, value):
        # Unique email validation
        qs = Employee.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Email must be unique.")
        return value


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'employee_id', 'phone', 'role', 'profile_image', 'password']
        read_only_fields = ['username']


class PayrollSerializer(serializers.ModelSerializer):
    employee_name = serializers.SerializerMethodField()
    employee_id_val = serializers.CharField(source='employee.employee_id', read_only=True)

    class Meta:
        model = Payroll
        fields = [
            'id', 'employee', 'employee_id_val', 'employee_name',
            'month', 'net_salary', 'created_at', 'updated_at'
        ]

    def get_employee_name(self, obj):
        return f"{obj.employee.first_name} {obj.employee.last_name}"


class AttendanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.SerializerMethodField()
    employee_id_val = serializers.CharField(source='employee.employee_id', read_only=True)

    class Meta:
        model = Attendance
        fields = [
            'id', 'employee', 'employee_id_val', 'employee_name',
            'date', 'status', 'created_at', 'updated_at'
        ]

    def get_employee_name(self, obj):
        return f"{obj.employee.first_name} {obj.employee.last_name}"


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is not correct.")
        return value
