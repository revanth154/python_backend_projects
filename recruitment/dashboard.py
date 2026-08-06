from django.db.models import Count
from django.utils import timezone

from .models import (
    JobPosition,
    Candidate,
    Interview,
    Offer,
    JobStatus,
    CandidateStatus,
    OfferStatus,
)


class RecruitmentDashboard:

    @staticmethod
    def get_dashboard_data():

        today = timezone.now().date()

        return {
            "open_positions": JobPosition.objects.filter(
                status=JobStatus.OPEN
            ).count(),

            "closed_positions": JobPosition.objects.filter(
                status=JobStatus.CLOSED
            ).count(),

            "candidates_in_pipeline": Candidate.objects.exclude(
                status__in=[
                    CandidateStatus.JOINED,
                    CandidateStatus.REJECTED,
                ]
            ).count(),

            "interviews_today": Interview.objects.filter(
                scheduled_date__date=today
            ).count(),

            "pending_offers": Offer.objects.filter(
                status=OfferStatus.PENDING
            ).count(),

            "joined_this_month": Candidate.objects.filter(
                status=CandidateStatus.JOINED,
                updated_at__month=today.month,
                updated_at__year=today.year,
            ).count(),

            "hiring_by_department": list(
                JobPosition.objects.values(
                    "department__name"
                ).annotate(
                    total=Count("id")
                )
            ),
        }