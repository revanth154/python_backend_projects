from datetime import date

from rest_framework import serializers
from .models import Employee


class EmployeeSerializer(serializers.ModelSerializer):

    class Meta:
        model = Employee
        fields = "__all__"
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )

    def validate_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Salary must be greater than zero."
            )
        return value

    def validate_phone(self, value):
        if len(value) != 10 or not value.isdigit():
            raise serializers.ValidationError(
                "Phone number must contain exactly 10 digits."
            )
        return value

    def validate_employee_id(self, value):
        if len(value) < 5:
            raise serializers.ValidationError(
                "Employee ID is too short."
            )
        return value

    def validate_email(self, value):
        return value.lower()

    def validate_dob(self, value):
        if value >= date.today():
            raise serializers.ValidationError(
                "DOB cannot be today or a future date."
            )
        return value

    def validate_joining_date(self, value):
        if value > date.today():
            raise serializers.ValidationError(
                "Joining date cannot be in the future."
            )
        return value

    def validate(self, attrs):
        if attrs["first_name"] == attrs["last_name"]:
            raise serializers.ValidationError(
                "First name and last name cannot be the same."
            )
        return attrs