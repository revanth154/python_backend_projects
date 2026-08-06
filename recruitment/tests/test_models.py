from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError

from departments.models import Department
from accounts.models import User

from recruitment.models import (
    JobPosition,
    Candidate,
    Interview,
    Offer,
    EmploymentType,
    JobStatus,
    CandidateStatus,
    InterviewType,
    InterviewStatus,
    OfferStatus,
)


class RecruitmentModelTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="IT"
        )

        self.user = User.objects.create_user(
            email="hr@test.com",
            employee_id="EMP1001",
            password="Admin123@",
            role="HR"
        )

        self.job = JobPosition.objects.create(
            job_code="JOB001",
            title="Python Developer",
            department=self.department,
            employment_type=EmploymentType.FULL_TIME,
            experience_required=2,
            location="Hyderabad",
            vacancies=5,
            salary_min=40000,
            salary_max=80000,
            status=JobStatus.OPEN,
            description="Python Django Developer"
        )

        resume = SimpleUploadedFile(
            "resume.pdf",
            b"dummy content",
            content_type="application/pdf"
        )

        self.candidate = Candidate.objects.create(
            candidate_id="CAN001",
            job_position=self.job,
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@test.com",
            phone="9876543210",
            resume=resume,
            skills="Python,Django",
            experience=2,
            current_company="ABC",
            expected_salary=60000,
            source="LinkedIn",
            status=CandidateStatus.APPLIED,
        )

    def test_job_creation(self):
        self.assertEqual(self.job.title, "Python Developer")
        self.assertEqual(self.job.status, JobStatus.OPEN)

    def test_candidate_creation(self):
        self.assertEqual(
            self.candidate.first_name,
            "Subhash"
        )

    def test_job_str(self):
        self.assertEqual(
            str(self.job),
            "JOB001 - Python Developer"
        )

    def test_candidate_str(self):
        self.assertEqual(
            str(self.candidate),
            "Subhash Kumar"
        )

    def test_interview_creation(self):

        interview = Interview.objects.create(
            candidate=self.candidate,
            interviewer=self.user,
            interview_type=InterviewType.HR,
            scheduled_date=timezone.now() + timedelta(days=2),
            status=InterviewStatus.SCHEDULED,
        )

        self.assertEqual(
            interview.status,
            InterviewStatus.SCHEDULED
        )

    def test_offer_creation(self):

        offer = Offer.objects.create(
            candidate=self.candidate,
            offered_salary=70000,
            joining_date=timezone.now().date() + timedelta(days=20),
            expiry_date=timezone.now().date() + timedelta(days=10),
            status=OfferStatus.PENDING,
        )

        self.assertEqual(
            offer.status,
            OfferStatus.PENDING
        )

    def test_salary_validation(self):

        job = JobPosition(
            job_code="JOB100",
            title="Tester",
            department=self.department,
            employment_type=EmploymentType.FULL_TIME,
            experience_required=2,
            location="Hyderabad",
            vacancies=2,
            salary_min=90000,
            salary_max=50000,
            status=JobStatus.OPEN,
            description="Testing"
        )

        with self.assertRaises(ValidationError):
            job.full_clean()

    def test_interview_date_validation(self):

        interview = Interview(
            candidate=self.candidate,
            interviewer=self.user,
            interview_type=InterviewType.HR,
            scheduled_date=timezone.now() - timedelta(days=1),
        )

        with self.assertRaises(ValidationError):
            interview.full_clean()