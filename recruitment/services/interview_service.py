from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from recruitment.models import (
    Interview,
    Candidate,
    CandidateStatus,
    InterviewStatus,
)


class InterviewService:
    """
    Business logic related to interviews.
    """

    @staticmethod
    @transaction.atomic
    def schedule_interview(validated_data):
        """
        Schedule a new interview.
        """

        candidate = validated_data["candidate"]
        interview_date = validated_data["scheduled_date"]

        if interview_date <= timezone.now():
            raise ValidationError(
                "Interview date cannot be in the past."
            )

        interview = Interview.objects.create(**validated_data)

        candidate.status = CandidateStatus.INTERVIEW_SCHEDULED
        candidate.save(update_fields=["status"])

        return interview

    @staticmethod
    @transaction.atomic
    def reschedule_interview(interview, new_date):

        if new_date <= timezone.now():
            raise ValidationError(
                "Interview date cannot be in the past."
            )

        interview.scheduled_date = new_date
        interview.save(update_fields=["scheduled_date"])

        return interview

    @staticmethod
    @transaction.atomic
    def submit_feedback(interview, feedback, rating):

        if rating < 1 or rating > 5:
            raise ValidationError(
                "Rating must be between 1 and 5."
            )

        interview.feedback = feedback
        interview.rating = rating
        interview.status = InterviewStatus.COMPLETED
        interview.save()

        candidate = interview.candidate
        candidate.status = CandidateStatus.INTERVIEWED
        candidate.save(update_fields=["status"])

        return interview

    @staticmethod
    def get_candidate_interviews(candidate):

        return Interview.objects.filter(
            candidate=candidate
        ).order_by("scheduled_date")

    @staticmethod
    def get_pending_interviews():

        return Interview.objects.filter(
            status=InterviewStatus.SCHEDULED
        ).order_by("scheduled_date")

    @staticmethod
    @transaction.atomic
    def cancel_interview(interview):

        interview.status = InterviewStatus.CANCELLED
        interview.save(update_fields=["status"])

        return interview