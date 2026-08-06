from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from recruitment.models import OnboardingChecklist
from departments.models import Department
from accounts.models import User
from employees.models import Employee

from recruitment.models import (
    JobPosition,
    Candidate,
    Interview,
    Offer,
    EmploymentType,
    JobStatus,
    InterviewType,
    OfferStatus,
    CandidateStatus,
)

from recruitment.services.recruitment_service import RecruitmentService
from recruitment.services.interview_service import InterviewService
from recruitment.services.offer_service import OfferService
from recruitment.services.onboarding_service import OnboardingService


class BaseRecruitmentTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="IT",
            code="IT01"
        )

        self.hr = User.objects.create_user(
            employee_id="HR0001",
            email="hr@test.com",
            first_name="HR",
            last_name="Admin",
            phone="9999999999",
            password="Password123",
            role="HR"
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
            description="Hiring Python Developer"
        )

        resume = SimpleUploadedFile(
            "resume.pdf",
            b"resume",
            content_type="application/pdf"
        )

        self.candidate = Candidate.objects.create(
            candidate_id="CAN001",
            job_position=self.job,
            first_name="John",
            last_name="Doe",
            email="john@test.com",
            phone="8888888888",
            resume=resume,
            skills="Python",
            experience=2,
            current_company="ABC",
            expected_salary=60000,
            source="LinkedIn",
        )


class RecruitmentServiceTest(BaseRecruitmentTest):

    def test_create_job(self):

        job = RecruitmentService.create_job({

            "job_code": "JOB100",
            "title": "Backend Engineer",
            "department": self.department,
            "employment_type": EmploymentType.FULL_TIME,
            "experience_required": 3,
            "location": "Hyderabad",
            "vacancies": 3,
            "salary_min": 40000,
            "salary_max": 80000,
            "status": JobStatus.OPEN,
            "description": "Hiring"

        })

        self.assertEqual(job.job_code, "JOB100")

    def test_apply_candidate(self):

        resume = SimpleUploadedFile(
            "resume.pdf",
            b"resume",
            content_type="application/pdf"
        )

        candidate = RecruitmentService.apply_candidate({

            "candidate_id": "CAN100",
            "job_position": self.job,
            "first_name": "Rahul",
            "last_name": "Kumar",
            "email": "rahul@test.com",
            "phone": "7777777777",
            "resume": resume,
            "skills": "Python",
            "experience": 2,
            "current_company": "XYZ",
            "expected_salary": 50000,
            "source": "LinkedIn"

        })

        self.assertEqual(candidate.status, CandidateStatus.APPLIED)


class InterviewServiceTest(BaseRecruitmentTest):

    def test_schedule_interview(self):

        interview = InterviewService.schedule_interview({

            "candidate": self.candidate,
            "interviewer": self.hr,
            "interview_type": InterviewType.HR,
            "scheduled_date": timezone.now() + timedelta(days=2)

        })

        self.assertEqual(
            interview.status,
            "SCHEDULED"
        )

    def test_submit_feedback(self):

        interview = Interview.objects.create(

            candidate=self.candidate,
            interviewer=self.hr,
            interview_type=InterviewType.HR,
            scheduled_date=timezone.now()+timedelta(days=1)

        )

        InterviewService.submit_feedback(

            interview,
            "Excellent",
            5

        )

        interview.refresh_from_db()

        self.assertEqual(interview.rating,5)
        self.assertEqual(interview.status,"COMPLETED")


class OfferServiceTest(BaseRecruitmentTest):

    def test_generate_offer(self):

        interview = Interview.objects.create(

            candidate=self.candidate,
            interviewer=self.hr,
            interview_type=InterviewType.HR,
            scheduled_date=timezone.now()+timedelta(days=1),
            status="COMPLETED"

        )

        offer = OfferService.generate_offer({

            "candidate": self.candidate,
            "offered_salary":65000,
            "joining_date":timezone.now().date()+timedelta(days=30),
            "expiry_date":timezone.now().date()+timedelta(days=10),
            "notes":"Welcome"

        })

        self.assertEqual(
            offer.status,
            OfferStatus.PENDING
        )

    def test_accept_offer(self):

        offer = Offer.objects.create(

            candidate=self.candidate,
            offered_salary=65000,
            joining_date=timezone.now().date()+timedelta(days=30),
            expiry_date=timezone.now().date()+timedelta(days=10)

        )

        OfferService.accept_offer(offer)

        offer.refresh_from_db()

        self.assertEqual(
            offer.status,
            OfferStatus.ACCEPTED
        )


class OnboardingServiceTest(BaseRecruitmentTest):

    def test_onboard_employee(self):

        offer = Offer.objects.create(

            candidate=self.candidate,
            offered_salary=70000,
            joining_date=timezone.now().date()+timedelta(days=30),
            expiry_date=timezone.now().date()+timedelta(days=10),
            status=OfferStatus.ACCEPTED)
        result = OnboardingService.onboard_employee(offer)
        employee=result["employee"]
        user=result["user"]
        candidate=result["candidate"]
        self.assertTrue( Employee.objects.filter( email=self.candidate.email).exists())

        employee=Employee.objects.get(email=self.candidate.email)
        self.assertEqual(user.role,"EMPLOYEE")
        self.assertEqual(user.employee_id,employee.employee_id)

        result["candidate"].refresh_from_db()

        self.assertEqual(result["candidate"].status, CandidateStatus.JOINED)
        self.assertEqual(result["candidate"].checklists.count(),5)
        