from django.db import models
from django.db.models import Q, F
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from departments.models import Department
from accounts.models import User

from .validators import (
    validate_resume_file,
    validate_document_file,
)


# ==========================================================
# CHOICES
# ==========================================================

class EmploymentType(models.TextChoices):
    FULL_TIME = "FULL_TIME", "Full Time"
    PART_TIME = "PART_TIME", "Part Time"
    CONTRACT = "CONTRACT", "Contract"
    INTERN = "INTERN", "Intern"


class JobStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    OPEN = "OPEN", "Open"
    CLOSED = "CLOSED", "Closed"
    ON_HOLD = "ON_HOLD", "On Hold"


class CandidateStatus(models.TextChoices):
    APPLIED = "APPLIED", "Applied"
    SCREENING = "SCREENING", "Screening"
    INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED", "Interview Scheduled"
    INTERVIEWED = "INTERVIEWED", "Interviewed"
    SELECTED = "SELECTED", "Selected"
    OFFERED = "OFFERED", "Offered"
    JOINED = "JOINED", "Joined"
    REJECTED = "REJECTED", "Rejected"


class InterviewType(models.TextChoices):
    HR = "HR", "HR"
    TECHNICAL = "TECHNICAL", "Technical"
    MANAGERIAL = "MANAGERIAL", "Managerial"
    FINAL = "FINAL", "Final"


class InterviewStatus(models.TextChoices):
    SCHEDULED = "SCHEDULED", "Scheduled"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"


class OfferStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACCEPTED = "ACCEPTED", "Accepted"
    REJECTED = "REJECTED", "Rejected"
    EXPIRED = "EXPIRED", "Expired"


class DocumentType(models.TextChoices):
    RESUME = "RESUME", "Resume"
    AADHAAR = "AADHAAR", "Aadhaar"
    PAN = "PAN", "PAN"
    EDUCATION = "EDUCATION", "Educational Certificate"
    EXPERIENCE = "EXPERIENCE", "Experience Certificate"
    PHOTO = "PHOTO", "Passport Photo"


class ChecklistStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    COMPLETED = "COMPLETED", "Completed"


# ==========================================================
# JOB POSITION
# ==========================================================

class JobPosition(models.Model):

    job_code = models.CharField(
        max_length=20,
        unique=True
    )

    title = models.CharField(
        max_length=200
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="job_positions"
    )

    employment_type = models.CharField(
        max_length=20,
        choices=EmploymentType.choices
    )

    experience_required = models.PositiveIntegerField()

    location = models.CharField(
        max_length=150
    )

    vacancies = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    salary_min = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    salary_max = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.DRAFT
    )

    description = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        db_table = "job_positions"

        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["job_code"]),
            models.Index(fields=["department"]),
            models.Index(fields=["status"]),
            models.Index(fields=["title"]),
        ]

        constraints = [
            models.CheckConstraint(
                check=Q(salary_max__gte=F("salary_min")),
                name="job_salary_range_valid"
            )
        ]

    def clean(self):
        if self.salary_max < self.salary_min:
            raise ValidationError(
                "Maximum salary must be greater than minimum salary."
            )
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.job_code} - {self.title}"


# ==========================================================
# CANDIDATE
# ==========================================================

class Candidate(models.Model):

    candidate_id = models.CharField(
        max_length=20,
        unique=True
    )

    job_position = models.ForeignKey(
        JobPosition,
        on_delete=models.PROTECT,
        related_name="candidates"
    )

    first_name = models.CharField(
        max_length=100
    )

    last_name = models.CharField(
        max_length=100
    )

    email = models.EmailField(
        unique=True
    )

    phone = models.CharField(
        max_length=15
    )

    resume = models.FileField(
        upload_to="recruitment/resumes/",
        validators=[validate_resume_file]
    )

    skills = models.TextField()

    experience = models.DecimalField(
        max_digits=4,
        decimal_places=1
    )

    current_company = models.CharField(
        max_length=200,
        blank=True
    )

    expected_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    source = models.CharField(
        max_length=100
    )

    status = models.CharField(
        max_length=30,
        choices=CandidateStatus.choices,
        default=CandidateStatus.APPLIED
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:

        db_table = "candidates"

        ordering = ["-created_at"]

        indexes = [
            models.Index(fields=["candidate_id"]),
            models.Index(fields=["email"]),
            models.Index(fields=["status"]),
        ]
        constraints=[
            models.UniqueConstraint(fields=["job_position", "email"], name="unique_candidate_application")
        ]
    def save(self,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


# ==========================================================
# INTERVIEW
# ==========================================================

class Interview(models.Model):

    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE,
        related_name="interviews"
    )

    interviewer = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="interviews"
    )

    interview_type = models.CharField(
        max_length=20,
        choices=InterviewType.choices
    )

    scheduled_date = models.DateTimeField()

    feedback = models.TextField(
        blank=True
    )

    rating = models.PositiveSmallIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(5)
        ]
    )

    status = models.CharField(
        max_length=20,
        choices=InterviewStatus.choices,
        default=InterviewStatus.SCHEDULED
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:

        db_table = "interviews"

        ordering = ["scheduled_date"]
        indexes= [
            models.Index(fields=["candidate"]),
            models.Index(fields=["interviewer"]),
            models.Index(fields=["scheduled_date"]),
            models.Index(fields=["status"])
          ]


    def clean(self):
        if self.scheduled_date < timezone.now():
            raise ValidationError(
                "Interview cannot be scheduled in the past."
            )
    def save(self,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)\
        
    def __str__(self):
        return f"{self.candidate} - {self.interview_type}"


# ==========================================================
# OFFER
# ==========================================================

class Offer(models.Model):

    candidate = models.OneToOneField(
        Candidate,
        on_delete=models.CASCADE,
        related_name="offer"
    )

    offered_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    joining_date = models.DateField()

    offer_date = models.DateField(
        auto_now_add=True
    )

    expiry_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=OfferStatus.choices,
        default=OfferStatus.PENDING
    )

    notes = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        db_table = "offers"
        odering =["-offer_date"]

    def clean(self):
        if self.expiry_date <= self.offer_date:
            raise ValidationError(
                "Expiry date must be after offer date."
            )
        if self.joining_date<=self.offer_date:
            raise ValidationError(
                "Joining date must be after offer date."
            )
    def save(self,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)

    def __str__(self):
        return f"Offer - {self.candidate}"


# ==========================================================
# CANDIDATE DOCUMENTS
# ==========================================================

class CandidateDocument(models.Model):

    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    document_type = models.CharField(
        max_length=30,
        choices=DocumentType.choices
    )

    document = models.FileField(
        upload_to="recruitment/documents/",
        validators=[validate_document_file]
    )

    verified = models.BooleanField(
        default=False
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = "candidate_documents"
        constraints=[
            models.UniqueConstraint(feilds=["candidate","document_type"],name="unique_candidate_document")
        ]

    def __str__(self):
        return f"{self.candidate} - {self.document_type}"


# ==========================================================
# ONBOARDING CHECKLIST
# ==========================================================

class OnboardingChecklist(models.Model):

    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE,
        related_name="checklists"
    )

    task_name = models.CharField(
        max_length=200
    )

    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=ChecklistStatus.choices,
        default=ChecklistStatus.PENDING
    )

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = "onboarding_checklists"
        ordering=["status","task_name",]
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
    def __str__(self):
        return self.task_name