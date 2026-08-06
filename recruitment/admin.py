from django.contrib import admin
from .models import JobPosition, Candidate


@admin.register(JobPosition)
class JobPositionAdmin(admin.ModelAdmin):
    list_display = (
        "job_code",
        "title",
        "department",
        "employment_type",
        "vacancies",
        "status",
    )
    list_filter = (
        "status",
        "department",
        "employment_type",
    )
    search_fields = (
        "job_code",
        "title",
        "location",
    )


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = (
        "candidate_id",
        "first_name",
        "last_name",
        "email",
        "status",
    )
    list_filter = (
        "status",
    )
    search_fields = (
        "candidate_id",
        "first_name",
        "last_name",
        "email",
    )