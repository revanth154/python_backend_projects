from rest_framework import serializers

from .models import Attendance


class CheckInSerializer(serializers.Serializer):
    """
    Serializer for employee check-in.
    Employee is automatically taken from the logged-in user.
    """

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )


class CheckOutSerializer(serializers.Serializer):
    """
    Serializer for employee check-out.
    Employee is automatically taken from the logged-in user.
    """

    break_hours = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        required=False,
        default=0,
    )

    remarks = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )


class AttendanceSerializer(serializers.ModelSerializer):
    """
    Main Attendance serializer.
    """

    employee_name = serializers.ReadOnlyField(
        source="employee.first_name"
    )

    class Meta:
        model = Attendance
        fields = [
            "id",
            "employee",
            "employee_name",
            "date",
            "check_in",
            "check_out",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        check_in = attrs.get(
            "check_in",
            getattr(self.instance, "check_in", None),
        )

        check_out = attrs.get(
            "check_out",
            getattr(self.instance, "check_out", None),
        )

        if (
            check_in
            and check_out
            and check_out < check_in
        ):
            raise serializers.ValidationError(
                "Check-out time cannot be before check-in time."
            )

        return attrs