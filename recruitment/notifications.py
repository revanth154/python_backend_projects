import logging

logger = logging.getLogger(__name__)


class RecruitmentNotificationService:
    """
    Recruitment Notification Service
    Currently uses logging.
    Can later be replaced with Email, SMS, WhatsApp, Celery, etc.
    """

    @staticmethod
    def notify_job_created(job):
        logger.info(
            f"JOB CREATED | {job.job_code} | {job.title}"
        )

    @staticmethod
    def notify_candidate_applied(candidate):
        logger.info(
            f"CANDIDATE APPLIED | {candidate.first_name} {candidate.last_name}"
        )

    @staticmethod
    def notify_interview_scheduled(interview):
        logger.info(
            f"INTERVIEW SCHEDULED | Candidate: {interview.candidate}"
        )

    @staticmethod
    def notify_offer_generated(offer):
        logger.info(
            f"OFFER GENERATED | Candidate: {offer.candidate}"
        )

    @staticmethod
    def notify_offer_accepted(offer):
        logger.info(
            f"OFFER ACCEPTED | Candidate: {offer.candidate}"
        )

    @staticmethod
    def notify_employee_onboarded(employee):
        logger.info(
            f"EMPLOYEE ONBOARDED | {employee.employee_id}"
        )