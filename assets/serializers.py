from rest_framework import serializers
from .models import Asset, AssetAssignment


class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = ["id", "asset_tag", "name", "category", "purchase_date", "purchase_value", "condition"]


class AssetAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssetAssignment
        fields = ["id", "asset", "employee", "assigned_at", "returned_at", "return_condition"]
        read_only_fields = fields


class ReturnAssetSerializer(serializers.Serializer):
    return_condition = serializers.ChoiceField(choices=Asset.Condition.choices)
