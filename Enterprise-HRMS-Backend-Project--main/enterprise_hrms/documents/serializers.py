from rest_framework import serializers
from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source='employee.full_name', read_only=True)

    class Meta:
        model = Document
        fields = [
            'id', 'employee', 'employee_name', 'document_type', 'file',
            'original_filename', 'uploaded_at',
        ]
        read_only_fields = ['id', 'original_filename', 'uploaded_at']
