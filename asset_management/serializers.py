from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    Asset,
    AssetAssignment,
    MaintenanceRecord,
    SupportTicket,
    SoftwareLicense,
    AuditLog,
)

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name"]
        read_only_fields = fields


class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = [
            "id", "asset_code", "name", "category", "serial_number",
            "purchase_date", "warranty_expiry_date", "vendor", "cost",
            "status", "location", "notes", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def validate(self, attrs):
        purchase_date = attrs.get("purchase_date", getattr(self.instance, "purchase_date", None))
        warranty_expiry_date = attrs.get(
            "warranty_expiry_date", getattr(self.instance, "warranty_expiry_date", None)
        )
        if warranty_expiry_date and purchase_date and warranty_expiry_date < purchase_date:
            raise serializers.ValidationError(
                "Warranty expiry date cannot be before purchase date."
            )
        return attrs

    def validate_asset_code(self, value):
        qs = Asset.objects.filter(asset_code=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Asset code must be unique.")
        return value


class AssetAssignmentSerializer(serializers.ModelSerializer):
    employee = UserMiniSerializer(read_only=True)
    asset = AssetSerializer(read_only=True)

    class Meta:
        model = AssetAssignment
        fields = [
            "id", "asset", "employee", "assigned_by", "assigned_at",
            "expected_return_date", "returned_at", "return_condition_notes",
        ]
        read_only_fields = fields


class AssignAssetInputSerializer(serializers.Serializer):
    asset_id = serializers.UUIDField()
    employee_id = serializers.IntegerField()
    expected_return_date = serializers.DateField(required=False, allow_null=True)


class ReturnAssetInputSerializer(serializers.Serializer):
    asset_id = serializers.UUIDField()
    condition_notes = serializers.CharField(required=False, allow_blank=True, default="")


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaintenanceRecord
        fields = [
            "id", "asset", "scheduled_by", "reason", "scheduled_date",
            "completed_date", "is_completed", "cost", "created_at",
        ]
        read_only_fields = ["id", "is_completed", "completed_date", "created_at"]


class SupportTicketSerializer(serializers.ModelSerializer):
    employee = UserMiniSerializer(read_only=True)
    assigned_engineer = UserMiniSerializer(read_only=True)

    class Meta:
        model = SupportTicket
        fields = [
            "id", "ticket_number", "employee", "asset", "category", "priority",
            "subject", "description", "status", "assigned_engineer",
            "resolution_notes", "created_at", "closed_at",
        ]
        read_only_fields = [
            "id", "ticket_number", "employee", "status", "assigned_engineer",
            "created_at", "closed_at",
        ]


class SupportTicketCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["asset", "category", "priority", "subject", "description"]


class SupportTicketUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupportTicket
        fields = ["category", "priority", "subject", "description",
                  "status", "assigned_engineer", "resolution_notes"]

    def validate(self, attrs):
        if self.instance and self.instance.status == "CLOSED":
            raise serializers.ValidationError("Closed support tickets cannot be edited.")
        return attrs


class SoftwareLicenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = SoftwareLicense
        fields = [
            "id", "software_name", "license_key", "vendor", "license_type",
            "purchase_date", "expiry_date", "assigned_employee", "status",
            "seats", "notes", "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]

    def validate(self, attrs):
        purchase_date = attrs.get("purchase_date", getattr(self.instance, "purchase_date", None))
        expiry_date = attrs.get("expiry_date", getattr(self.instance, "expiry_date", None))
        if expiry_date and purchase_date and expiry_date < purchase_date:
            raise serializers.ValidationError(
                "License expiry date cannot be before purchase date."
            )
        return attrs


class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = [
            "id", "action", "performed_by", "target_type", "target_id",
            "description", "metadata", "created_at",
        ]
        read_only_fields = fields
