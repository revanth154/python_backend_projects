from rest_framework import serializers

from .models import (
    LeaveType,
    LeaveBalance,
    LeaveRequest,
)


class LeaveTypeSerializer(serializers.ModelSerializer):

    class Meta:
        model = LeaveType
        fields = "__all__"


class LeaveBalanceSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source="employee.full_name",
        read_only=True,
    )

    leave_type_name = serializers.CharField(
        source="leave_type.name",
        read_only=True,
    )

    class Meta:
        model = LeaveBalance
        fields = "__all__"


class LeaveRequestSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source="employee.full_name",
        read_only=True,
    )

    leave_type_name = serializers.CharField(
        source="leave_type.name",
        read_only=True,
    )

    class Meta:
        model = LeaveRequest

        fields = [
            "id",
            "employee",
            "employee_name",
            "leave_type",
            "leave_type_name",
            "start_date",
            "end_date",
            "total_days",
            "reason",
            "status",
            "manager_comments",
            "hr_comments",
            "applied_at",
            "approved_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = (
            "employee",
            "employee_name",
            "leave_type_name",
            "status",
            "total_days",
            "manager_comments",
            "hr_comments",
            "applied_at",
            "approved_at",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):

        start_date = attrs.get("start_date")
        end_date = attrs.get("end_date")

        if start_date and end_date:

            if end_date < start_date:
                raise serializers.ValidationError(
                    {
                        "end_date": "End date cannot be before start date."
                    }
                )

        reason = attrs.get("reason")

        if not reason or not reason.strip():
            raise serializers.ValidationError(
                {
                    "reason": "Reason is required."
                }
            )

        return attrs