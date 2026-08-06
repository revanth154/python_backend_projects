from rest_framework import serializers
from .models import LeaveRequest


class LeaveRequestSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.full_name', read_only=True)
    total_days = serializers.IntegerField(read_only=True)

    class Meta:
        model = LeaveRequest
        fields = [
            'id', 'employee', 'employee_name', 'leave_type', 'reason',
            'start_date', 'end_date', 'total_days', 'status',
            'manager_remarks', 'hr_remarks', 'approved_by_manager', 'approved_by_hr',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'status', 'manager_remarks', 'hr_remarks',
            'approved_by_manager', 'approved_by_hr', 'created_at', 'updated_at',
        ]

    def validate(self, attrs):
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError("Start date must be before end date.")
        return attrs


class LeaveActionSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True)
