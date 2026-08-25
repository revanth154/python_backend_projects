from rest_framework import serializers
from .models import JobOpening, Candidate, Application


class JobOpeningSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobOpening
        fields = ["id", "title", "department", "headcount", "status"]


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ["id", "job_opening", "candidate", "stage", "applied_at"]
        read_only_fields = fields


class AdvanceStageSerializer(serializers.Serializer):
    target_stage = serializers.ChoiceField(choices=Application.Stage.choices)
