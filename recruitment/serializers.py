from rest_framework import serializers

from .models import (
    JobPosition,
    Candidate,
    Interview,
    Offer,
)


class JobPositionSerializer(serializers.ModelSerializer):

    class Meta:
        model = JobPosition
        fields = "__all__"


class CandidateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Candidate
        fields = "__all__"


class InterviewSerializer(serializers.ModelSerializer):

    class Meta:
        model = Interview
        fields = "__all__"


class OfferSerializer(serializers.ModelSerializer):

    class Meta:
        model = Offer
        fields = "__all__"