from rest_framework import serializers

from .models import (
    ApprovalHistory,
    ApprovalRequest,
    ApprovalStep,
    ApprovalWorkflow,
    Notification,
    NotificationTemplate,
)


class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = [
            "id", "code", "module", "event", "title_template",
            "message_template", "is_active", "created_at", "updated_at",
        ]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id", "user", "template", "module", "title", "message",
            "reference_type", "reference_id", "is_read", "read_at", "created_at",
        ]
        read_only_fields = ["read_at", "created_at"]


class NotificationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["user", "module", "title", "message", "template", "reference_type", "reference_id"]


class ApprovalStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalStep
        fields = ["id", "workflow", "step_order", "step_name", "approver_role", "approver_user", "is_mandatory"]

    def validate(self, attrs):
        role = attrs.get("approver_role", getattr(self.instance, "approver_role", None))
        user = attrs.get("approver_user", getattr(self.instance, "approver_user", None))
        if not role and not user:
            raise serializers.ValidationError("Either approver_role or approver_user must be set.")
        return attrs


class ApprovalWorkflowSerializer(serializers.ModelSerializer):
    steps = ApprovalStepSerializer(many=True, read_only=True)

    class Meta:
        model = ApprovalWorkflow
        fields = ["id", "name", "module", "description", "is_active", "steps", "created_at", "updated_at"]


class ApprovalHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ApprovalHistory
        fields = ["id", "request", "step", "action", "acted_by", "remarks", "acted_at"]
        read_only_fields = fields


class ApprovalRequestSerializer(serializers.ModelSerializer):
    history = ApprovalHistorySerializer(many=True, read_only=True)
    current_step_name = serializers.CharField(source="current_step.step_name", read_only=True, default=None)

    class Meta:
        model = ApprovalRequest
        fields = [
            "id", "workflow", "module", "reference_type", "reference_id", "requested_by",
            "current_step", "current_step_name", "status", "history",
            "created_at", "updated_at", "completed_at",
        ]
        read_only_fields = ["status", "current_step", "created_at", "updated_at", "completed_at"]


class ApprovalStartSerializer(serializers.Serializer):
    workflow_id = serializers.IntegerField()
    module = serializers.CharField()
    reference_type = serializers.CharField()
    reference_id = serializers.IntegerField()


class ApprovalActionSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, default="")
