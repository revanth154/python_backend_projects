from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from departments.models import Department

from recruitment.models import (
    JobPosition,
    Candidate,
    Interview,
    EmploymentType,
    JobStatus,
    InterviewType,
)


class RecruitmentAPITest(APITestCase):

    def setUp(self):

        self.hr = User.objects.create_user(
            employee_id="EMP001",
            email="hr@test.com",
            first_name="HR",
            last_name="Admin",
            phone="9999999999",
            password="Password123",
            role="HR",
        )

        self.client.force_authenticate(user=self.hr)

        self.department = Department.objects.create(
            name="IT",
            code="IT01",
        )

        self.job = JobPosition.objects.create(
            job_code="JOB001",
            title="Python Developer",
            department=self.department,
            employment_type=EmploymentType.FULL_TIME,
            experience_required=2,
            location="Hyderabad",
            vacancies=2,
            salary_min=50000,
            salary_max=70000,
            status=JobStatus.OPEN,
            description="Hiring Python Developers",
        )

        resume = SimpleUploadedFile(
            "resume.pdf",
            b"resume",
            content_type="application/pdf",
        )

        self.candidate = Candidate.objects.create(
            candidate_id="CAN001",
            job_position=self.job,
            first_name="John",
            last_name="Doe",
            email="john@test.com",
            phone="8888888888",
            resume=resume,
            skills="Python,Django",
            experience=2,
            current_company="ABC",
            expected_salary=60000,
            source="LinkedIn",
        )

    # -----------------------
    # Job APIs
    # -----------------------

    def test_job_list(self):

        response = self.client.get(
            reverse("job-position-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_job_create(self):

        data = {
            "job_code": "JOB100",
            "title": "Backend Engineer",
            "department": self.department.id,
            "employment_type": EmploymentType.FULL_TIME,
            "experience_required": 3,
            "location": "Hyderabad",
            "vacancies": 4,
            "salary_min": 60000,
            "salary_max": 90000,
            "status": JobStatus.OPEN,
            "description": "Hiring",
        }

        response = self.client.post(
            reverse("job-position-list"),
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_job_update(self):

        response = self.client.patch(
            reverse(
                "job-position-detail",
                args=[self.job.id],
            ),
            {
                "title": "Senior Python Developer"
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_job_delete(self):
        job=JobPosition.objects.create(

        
        job_code="JOB999",
        title="QA Engineer",
        department=self.department,
        employment_type=EmploymentType.FULL_TIME,
        experience_required=2,
        location="Hyderabad",
        vacancies=2,
        salary_min=40000,
        salary_max=70000,
        status=JobStatus.OPEN,
        description="Testing",
     )

        response = self.client.delete(
            reverse(
                "job-position-detail",
                args=[self.job.id],
            )
        )

        self.assertIn(
            response.status_code,
            [
                status.HTTP_204_NO_CONTENT,
                status.HTTP_400_BAD_REQUEST,
            ],
        )
    def test_job_delete_protected(self):
        response=self.client.delete(reverse("job-position-detail",args=[self.job.id],))

        self.assertNotEqual(response.status_code,status.HTTP_204_NO_CONTENT,)
        self.assertTrue(JobPosition.objects.filter(id=self.job.id).exists())

    # -----------------------
    # Candidate APIs
    # -----------------------

    def test_candidate_list(self):

        response = self.client.get(
            reverse("candidate-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -----------------------
    # Interview APIs
    # -----------------------

    def test_interview_create(self):

        data = {
            "candidate": self.candidate.id,
            "interviewer": self.hr.id,
            "interview_type": InterviewType.HR,
            "scheduled_date": (
                timezone.now() + timedelta(days=2)
            ).isoformat(),
        }

        response = self.client.post(
            reverse("interview-list"),
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    # -----------------------
    # Offer APIs
    # -----------------------

    def test_offer_create(self):

        Interview.objects.create(
            candidate=self.candidate,
            interviewer=self.hr,
            interview_type=InterviewType.HR,
            scheduled_date=timezone.now() + timedelta(days=1),
            status="COMPLETED",
        )

        data = {
            "candidate": self.candidate.id,
            "offered_salary": 65000,
            "joining_date": (
                timezone.now().date() + timedelta(days=30)
            ),
            "expiry_date": (
                timezone.now().date() + timedelta(days=10)
            ),
            "notes": "Welcome",
        }

        response = self.client.post(
            reverse("offer-list"),
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )