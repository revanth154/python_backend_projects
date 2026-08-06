import os

from rest_framework import serializers

from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    """
    Serializer for employee document uploads.
    """

    class Meta:
        model = Document
        fields = "__all__"

    def validate_file(self, value):
        """
        Validate uploaded file type and size.
        """

        allowed_extensions = [
            ".pdf",
            ".png",
            ".jpg",
            ".jpeg",
        ]

        extension = os.path.splitext(value.name)[1].lower()

        if extension not in allowed_extensions:
            raise serializers.ValidationError(
                "Unsupported file type. Allowed types are PDF, PNG, JPG, and JPEG."
            )

        max_size = 5 * 1024 * 1024  # 5 MB

        if value.size > max_size:
            raise serializers.ValidationError(
                "Maximum file size is 5 MB."
            )

        return value