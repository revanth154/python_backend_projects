from rest_framework import serializers
from .models import Department


class DepartmentSerializer(serializers.ModelSerializer):
    """
    Serializer for Department Model
    """

    employee_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Department
        fields = [
            "id",
            "name",
            "code",
            "manager",
            "description",
            "employee_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )

    def validate_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError(
                "Department name must contain at least 2 characters."
            )
        return value

    def validate_code(self, value):
        value = value.upper()

        if len(value) < 2:
            raise serializers.ValidationError(
                "Department code is too short."
            )

        return value