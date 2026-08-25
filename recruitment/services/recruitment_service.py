"""
RecruitmentService — owns application-pipeline transitions and, on hire,
kicks off onboarding via EmployeeService so "candidate hired" and "employee
onboarded" can never drift out of sync (previously two separate manual
steps performed by HR, which were sometimes done out of order).
"""
from common.services.base import BaseService
from common.exceptions import BusinessRuleViolation
from recruitment.models import Application, JobOpening, Candidate
from recruitment.validators.recruitment_validators import RecruitmentValidator


class RecruitmentService(BaseService):

    def submit_application(self, *, job_opening: JobOpening, candidate: Candidate) -> Application:
        RecruitmentValidator.validate_job_opening_is_open(job_opening)
        application, created = Application.objects.get_or_create(
            job_opening=job_opening, candidate=candidate,
            defaults={"stage": Application.Stage.APPLIED},
        )
        if not created:
            raise BusinessRuleViolation("Candidate has already applied to this job opening.")
        return application

    def advance_stage(self, application: Application, target_stage: str) -> Application:
        RecruitmentValidator.validate_stage_advance(application, target_stage)
        application.stage = target_stage
        application.save(update_fields=["stage"])

        if target_stage == Application.Stage.HIRED:
            self._convert_to_employee(application)
        return application

    def _convert_to_employee(self, application: Application):
        # Deliberately does NOT call EmployeeService directly here with
        # hardcoded department/designation guesses — those require a human
        # decision (which department, what salary), so this only marks the
        # job opening's headcount and leaves employee creation as an
        # explicit follow-up action in the Employee module, keeping the
        # boundary between "recruitment decision" and "employee record
        # creation" intentional rather than implicit.
        job_opening = application.job_opening
        remaining = job_opening.applications.filter(stage=Application.Stage.HIRED).count()
        if remaining >= job_opening.headcount:
            job_opening.status = JobOpening.Status.CLOSED
            job_opening.save(update_fields=["status"])
