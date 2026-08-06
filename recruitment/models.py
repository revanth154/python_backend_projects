from django.db import models
from django.core.validators import MinValueValidator
from departments.models import Department
from employees.models import Employee
from accounts.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
# ===========================
# Choice Classes
# ===========================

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


# ===========================
# Job Position
# ===========================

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

    experience_required = models.PositiveIntegerField(
        help_text="Experience required in years"
    )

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
    def clean(self):
        if self.salary_max<self.salary_min:
            raise ValidationError("Maximum salary must be greater than minimum salary.")
    
    def save(self,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)

    def __str__(self):
        return f"{self.job_code} - {self.title}"

# ===========================
# Candidate
# ===========================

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
        upload_to="recruitment/resumes/"
    )

    skills = models.TextField()

    experience = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        help_text="Years of Experience"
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
        max_length=100,
        help_text="LinkedIn, Referral, Naukri, Company Website"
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

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

# ===========================
# Interview
# ===========================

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
        default=0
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
    def clean(self):
        if self.scheduled_date< timezone.now():
            raise ValidationError("Interview cannot be scheduled in the past " )
    def save(self ,*args,**kwargs):
        self.full_clean()
        super().save(*args,**kwargs)
    def __str__(self):
        return f"{self.candidate} - {self.interview_type}"

# ===========================
# Offer
# ===========================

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

    def __str__(self):
        return f"Offer - {self.candidate}"

# ===========================
# Document Type Choices
# ===========================

class DocumentType(models.TextChoices):
    RESUME = "RESUME", "Resume"
    AADHAAR = "AADHAAR", "Aadhaar"
    PAN = "PAN", "PAN Card"
    EDUCATION = "EDUCATION", "Education Certificate"
    EXPERIENCE = "EXPERIENCE", "Experience Certificate"
    PHOTO = "PHOTO", "Passport Photo"


# ===========================
# Checklist Status
# ===========================

class ChecklistStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    COMPLETED = "COMPLETED", "Completed"


# ===========================
# Candidate Documents
# ===========================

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
        upload_to="recruitment/documents/"
    )

    verified = models.BooleanField(
        default=False
    )

    uploaded_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        db_table = "candidate_documents"

    def __str__(self):
        return f"{self.candidate} - {self.document_type}"


# ===========================
# Onboarding Checklist
# ===========================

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

    def __str__(self):
        return self.task_name