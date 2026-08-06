from datetime import date

from django.db import transaction
from django.core.exceptions import ValidationError

from accounts.models import User
from employees.models import Employee

from recruitment.models import (
    OfferStatus,
    CandidateStatus,
    OnboardingChecklist,
    ChecklistStatus,
)


class OnboardingService:
    """
    Business logic for employee onboarding.
    """

    @staticmethod
    @transaction.atomic
    def onboard_employee(offer):

        if offer.status != OfferStatus.ACCEPTED:
            raise ValidationError(
                "Employee onboarding can start only after offer acceptance."
            )

        candidate = offer.candidate

        # Prevent duplicate employee
        if Employee.objects.filter(email=candidate.email).exists():
            raise ValidationError(
                "Employee already exists."
            )

        # Generate unique Employee ID
        employee_number = 1

        while User.objects.filter(
            employee_id=f"EMP{employee_number:04d}"
        ).exists():
            employee_number += 1

        employee_id = f"EMP{employee_number:04d}"

        # Create Employee
        employee = Employee.objects.create(
            employee_id=employee_id,
            first_name=candidate.first_name,
            last_name=candidate.last_name,
            email=candidate.email,
            phone=candidate.phone,
            dob=date(2000, 1, 1),
            gender="MALE",
            department=candidate.job_position.department,
            designation=candidate.job_position.title,
            salary=offer.offered_salary,
            joining_date=offer.joining_date,
            status=True,
        )

        # Create User Account
        user = User.objects.create(
            employee_id=employee.employee_id,
            email=candidate.email,
            first_name=candidate.first_name,
            last_name=candidate.last_name,
            phone=candidate.phone,
            role="EMPLOYEE",
            is_active=True,
            is_staff=False,
        )

        user.set_password("Welcome@123")
        user.save()

        # Update Candidate Status
        candidate.status = CandidateStatus.JOINED
        candidate.save(update_fields=["status"])

        # Create Onboarding Checklist
        tasks = [
            "Document Verification",
            "System Access",
            "Official Email Creation",
            "ID Card Generation",
            "Asset Allocation",
        ]

        for task in tasks:
            OnboardingChecklist.objects.create(
                candidate=candidate,
                task_name=task,
                status=ChecklistStatus.PENDING,
            )

        return {
            "employee": employee,
            "user": user,
            "candidate": candidate,
        }

    @staticmethod
    def complete_task(task):
        task.status = ChecklistStatus.COMPLETED
        task.save(update_fields=["status"])
        return task

    @staticmethod
    def get_pending_tasks(candidate):
        return candidate.checklists.filter(
            status=ChecklistStatus.PENDING
        )

    @staticmethod
    def get_completed_tasks(candidate):
        return candidate.checklists.filter(
            status=ChecklistStatus.COMPLETED
        )