from rest_framework import serializers
from datetime import date


def validate_salary(value):
    if value <= 0:
        raise serializers.ValidationError(
            "Salary must be greater than zero."
        )
    return value


def validate_phone(value):
    if len(value) != 10 or not value.isdigit():
        raise serializers.ValidationError(
            "Phone number must contain exactly 10 digits."
        )
    return value


def validate_joining_date(value):
    if value > date.today():
        raise serializers.ValidationError(
            "Joining date cannot be in the future."
        )
    return value


def validate_leave_dates(start_date, end_date):
    if start_date > end_date:
        raise serializers.ValidationError(
            "Start date must be before end date."
        )


def validate_attendance_date(value):
    if value > date.today():
        raise serializers.ValidationError(
            "Attendance cannot be marked for a future date."
        )
    return value