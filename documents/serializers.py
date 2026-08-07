from rest_framework import serializers
from .models import EmployeeDocument
from employees.models import Employee

class EmployeeDocumentSerializer(serializers.ModelSerializer):
    employee_id = serializers.CharField(source='employee.employee_id', read_only=True)

    class Meta:
        model = EmployeeDocument
        fields = ['id', 'employee', 'employee_id', 'document_name', 'document_type', 'file', 'uploaded_at']
        read_only_fields = ['id', 'uploaded_at']

    def validate(self, attrs):
        return attrs
