from django.db import transaction
from django.core.exceptions import ValidationError

from recruitment.models import (
    JobPosition,
    Candidate,
    CandidateStatus,
)


class RecruitmentService:
    """
    Service class for Recruitment business logic.
    """

    @staticmethod
    @transaction.atomic
    def create_job(validated_data):
        """
        Create a new job position.
        """

        job = JobPosition.objects.create(**validated_data)

        return job

    @staticmethod
    @transaction.atomic
    def apply_candidate(validated_data):
        """
        Apply candidate for a job.
        """

        email = validated_data.get("email")
        job = validated_data.get("job_position")

        # Prevent duplicate application
        if Candidate.objects.filter(
            email=email,
            job_position=job
        ).exists():
            raise ValidationError(
                "Candidate has already applied for this job."
            )

        candidate = Candidate.objects.create(
            **validated_data
        )

        return candidate

    @staticmethod
    def get_job(job_id):
        return JobPosition.objects.get(id=job_id)

    @staticmethod
    def get_candidate(candidate_id):
        return Candidate.objects.get(id=candidate_id)

    @staticmethod
    @transaction.atomic
    def update_candidate(candidate, validated_data):

        for key, value in validated_data.items():
            setattr(candidate, key, value)

        candidate.save()

        return candidate

    @staticmethod
    @transaction.atomic
    def reject_candidate(candidate):

        candidate.status = CandidateStatus.REJECTED

        candidate.save(update_fields=["status"])

        return candidate

    @staticmethod
    @transaction.atomic
    def shortlist_candidate(candidate):

        candidate.status = CandidateStatus.SELECTED

        candidate.save(update_fields=["status"])

        return candidate