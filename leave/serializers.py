from rest_framework import serializers
from .models import LeaveRequest, LeaveBalance


class LeaveRequestReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRequest
        fields = ["id", "employee", "leave_type", "start_date", "end_date", "days_count", "status", "reason"]
        read_only_fields = fields


class LeaveApplySerializer(serializers.Serializer):
    leave_type_id = serializers.IntegerField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    reason = serializers.CharField(allow_blank=True, required=False, default="")


class LeaveBalanceSerializer(serializers.ModelSerializer):
    remaining_days = serializers.DecimalField(max_digits=5, decimal_places=1, read_only=True)

    class Meta:
        model = LeaveBalance
        fields = ["leave_type", "year", "allocated_days", "used_days", "remaining_days"]
