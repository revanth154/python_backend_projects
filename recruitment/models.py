from django.db import models


class JobOpening(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
        ON_HOLD = "on_hold", "On Hold"

    title = models.CharField(max_length=150)
    department = models.ForeignKey("employee.Department", on_delete=models.CASCADE, related_name="job_openings")
    headcount = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)


class Candidate(models.Model):
    full_name = models.CharField(max_length=150)
    email = models.EmailField()
    resume_url = models.URLField(blank=True)


class Application(models.Model):
    class Stage(models.TextChoices):
        APPLIED = "applied", "Applied"
        SCREENING = "screening", "Screening"
        INTERVIEW = "interview", "Interview"
        OFFER = "offer", "Offer"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"

    # Explicit forward-only stage order — the pre-refactor code let an
    # application move to any stage from any stage via a generic PATCH,
    # which let "Hired" flip back to "Applied" by accident more than once.
    STAGE_ORDER = [Stage.APPLIED, Stage.SCREENING, Stage.INTERVIEW, Stage.OFFER, Stage.HIRED]

    job_opening = models.ForeignKey(JobOpening, on_delete=models.CASCADE, related_name="applications")
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="applications")
    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.APPLIED)
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("job_opening", "candidate")
