from rest_framework import serializers
from .models import AttendanceRecord


class AttendanceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttendanceRecord
        fields = ["id", "employee", "date", "check_in", "check_out", "status", "overtime_minutes"]
        read_only_fields = fields
