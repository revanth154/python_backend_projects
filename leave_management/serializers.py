from rest_framework import serializers

from accounts.models import Employee
from .models import LeaveType, LeaveBalance, LeaveRequest, AuditLog, Notification


class LeaveTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveType
        fields = [
            'id', 'name', 'code', 'annual_quota', 'is_paid', 'description',
            'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class LeaveBalanceSerializer(serializers.ModelSerializer):
    leave_type_code = serializers.CharField(source='leave_type.code', read_only=True)
    leave_type_name = serializers.CharField(source='leave_type.name', read_only=True)
    employee_code = serializers.CharField(source='employee.employee_code', read_only=True)

    class Meta:
        model = LeaveBalance
        fields = [
            'id', 'employee', 'employee_code', 'leave_type', 'leave_type_code', 'leave_type_name',
            'allocated_days', 'used_days', 'remaining_days', 'year',
        ]
        read_only_fields = ['id', 'remaining_days']


class AuditLogSerializer(serializers.ModelSerializer):
    performed_by_code = serializers.CharField(source='performed_by.employee_code', read_only=True)

    class Meta:
        model = AuditLog
        fields = ['id', 'action', 'performed_by', 'performed_by_code', 'remarks', 'timestamp']


class LeaveRequestSerializer(serializers.ModelSerializer):
    """Read serializer - used for list/retrieve."""

    employee_code = serializers.CharField(source='employee.employee_code', read_only=True)
    employee_name = serializers.SerializerMethodField()
    leave_type_code = serializers.CharField(source='leave_type.code', read_only=True)
    department = serializers.CharField(source='employee.department.code', read_only=True, default=None)
    audit_logs = AuditLogSerializer(many=True, read_only=True)

    class Meta:
        model = LeaveRequest
        fields = [
            'id', 'employee', 'employee_code', 'employee_name', 'department',
            'leave_type', 'leave_type_code', 'start_date', 'end_date', 'total_days',
            'reason', 'status', 'manager_comments', 'hr_comments',
            'manager_approved_by', 'hr_approved_by',
            'applied_at', 'approved_at', 'created_at', 'updated_at', 'audit_logs',
        ]
        read_only_fields = [
            'id', 'employee', 'total_days', 'status', 'manager_comments', 'hr_comments',
            'manager_approved_by', 'hr_approved_by', 'applied_at', 'approved_at',
            'created_at', 'updated_at',
        ]

    def get_employee_name(self, obj):
        user = obj.employee.user
        return user.get_full_name() or user.username


class LeaveApplySerializer(serializers.Serializer):
    """Write serializer for POST /apply/ - delegates to LeaveService."""

    leave_type = serializers.PrimaryKeyRelatedField(queryset=LeaveType.objects.filter(is_active=True))
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    reason = serializers.CharField(required=False, allow_blank=True, default='')

    def validate(self, attrs):
        if attrs['end_date'] < attrs['start_date']:
            raise serializers.ValidationError('End date must be greater than or equal to start date.')
        return attrs


class LeaveDecisionSerializer(serializers.Serializer):
    """Write serializer for approve/reject/final-approve endpoints."""

    comments = serializers.CharField(required=False, allow_blank=True, default='')


class EmployeeLeaveSummarySerializer(serializers.Serializer):
    leave_type = serializers.CharField()
    leave_type_name = serializers.CharField()
    allocated_days = serializers.DecimalField(max_digits=6, decimal_places=1)
    used_days = serializers.DecimalField(max_digits=6, decimal_places=1)
    remaining_days = serializers.DecimalField(max_digits=6, decimal_places=1)
    year = serializers.IntegerField()


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ['id', 'message', 'leave_request', 'is_read', 'created_at']
