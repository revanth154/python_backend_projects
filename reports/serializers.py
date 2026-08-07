from rest_framework import serializers
from .models import GeneratedReport

class GeneratedReportSerializer(serializers.ModelSerializer):
    created_by_email = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = GeneratedReport
        fields = ['id', 'report_type', 'format', 'file', 'created_by', 'created_by_email', 'created_at']
        read_only_fields = ['id', 'file', 'created_by', 'created_at']

    def validate(self, attrs):
        # Validation rules if any
        return attrs
