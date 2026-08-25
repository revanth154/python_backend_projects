from common.validators.base import BaseValidator
from recruitment.models import Application, JobOpening


class RecruitmentValidator(BaseValidator):

    @classmethod
    def validate_job_opening_is_open(cls, job_opening: JobOpening):
        cls.require(job_opening.status == JobOpening.Status.OPEN,
                     "Cannot apply to a job opening that is not open.")

    @classmethod
    def validate_stage_advance(cls, application: Application, target_stage: str):
        if target_stage == Application.Stage.REJECTED:
            cls.require(application.stage != Application.Stage.HIRED,
                         "Cannot reject a candidate who is already hired.")
            return
        order = Application.STAGE_ORDER
        cls.require(application.stage in order, "Cannot advance from a terminal stage.")
        current_index = order.index(application.stage)
        target_index = order.index(target_stage) if target_stage in order else -1
        cls.require(
            target_index == current_index + 1,
            f"Cannot move from '{application.stage}' directly to '{target_stage}'. "
            f"Stages must advance one step at a time.",
        )
