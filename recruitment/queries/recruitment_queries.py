from common.queries.base import BaseQuery
from recruitment.models import JobOpening, Application


class JobOpeningQuery(BaseQuery):
    model = JobOpening

    @classmethod
    def open_positions(cls):
        return JobOpening.objects.filter(status=JobOpening.Status.OPEN).select_related("department")


class ApplicationQuery(BaseQuery):
    model = Application

    @classmethod
    def base_queryset(cls):
        return Application.objects.select_related("job_opening", "candidate")

    @classmethod
    def pipeline_for_opening(cls, job_opening_id):
        return cls.base_queryset().filter(job_opening_id=job_opening_id).order_by("stage")
