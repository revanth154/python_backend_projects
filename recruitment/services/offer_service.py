from django.db import transaction
from django.core.exceptions import ValidationError

from recruitment.models import (
    Offer,
    Interview,
    CandidateStatus,
    OfferStatus,
    InterviewStatus,
)


class OfferService:
    """
    Business logic related to offer management.
    """

    @staticmethod
    @transaction.atomic
    def generate_offer(validated_data):
        """
        Generate an offer after all interviews are completed.
        """

        candidate = validated_data["candidate"]

        pending_interviews = Interview.objects.filter(
            candidate=candidate
        ).exclude(
            status=InterviewStatus.COMPLETED
        )

        if pending_interviews.exists():
            raise ValidationError(
                "Offer cannot be generated until all interviews are completed."
            )

        if Offer.objects.filter(candidate=candidate).exists():
            raise ValidationError(
                "Offer already exists for this candidate."
            )

        offer = Offer.objects.create(**validated_data)

        candidate.status = CandidateStatus.OFFERED
        candidate.save(update_fields=["status"])

        return offer

    @staticmethod
    @transaction.atomic
    def accept_offer(offer):
        """
        Candidate accepts the offer.
        """

        if offer.status != OfferStatus.PENDING:
            raise ValidationError(
                "Only pending offers can be accepted."
            )

        offer.status = OfferStatus.ACCEPTED
        offer.save(update_fields=["status"])

        candidate = offer.candidate
        candidate.status = CandidateStatus.JOINED
        candidate.save(update_fields=["status"])

        return offer

    @staticmethod
    @transaction.atomic
    def reject_offer(offer):
        """
        Candidate rejects the offer.
        """

        if offer.status != OfferStatus.PENDING:
            raise ValidationError(
                "Only pending offers can be rejected."
            )

        offer.status = OfferStatus.REJECTED
        offer.save(update_fields=["status"])

        candidate = offer.candidate
        candidate.status = CandidateStatus.REJECTED
        candidate.save(update_fields=["status"])

        return offer

    @staticmethod
    def get_offer(candidate):

        return Offer.objects.filter(
            candidate=candidate
        ).first()

    @staticmethod
    def get_pending_offers():

        return Offer.objects.filter(
            status=OfferStatus.PENDING
        )

    @staticmethod
    def get_accepted_offers():

        return Offer.objects.filter(
            status=OfferStatus.ACCEPTED
        )

    @staticmethod
    def get_rejected_offers():

        return Offer.objects.filter(
            status=OfferStatus.REJECTED
        )