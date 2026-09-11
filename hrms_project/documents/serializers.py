from rest_framework import serializers

from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "employee", "file", "uploaded_by", "uploaded_at", "description"]
        read_only_fields = ["uploaded_by", "uploaded_at"]
