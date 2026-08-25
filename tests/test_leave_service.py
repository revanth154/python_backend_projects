"""
Example unit tests showing WHY the service-layer split matters for
testability: LeaveService.apply_leave / approve_leave can be tested with
plain Django TestCase + ORM fixtures — no client requests, no serializer
involved, no signals to mock.

Run with: python manage.py test tests
(Assumes this scaffold is merged into a Django project with these apps
installed and migrated.)
"""
from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User

from employee.models import Employee, Department, Designation
from leave.models import LeaveType, LeaveBalance, LeaveRequest
from leave.services.leave_service import LeaveService
from common.exceptions import BusinessRuleViolation, ValidationFailure


class LeaveServiceTests(TestCase):
    def setUp(self):
        dept = Department.objects.create(name="Engineering", code="ENG")
        designation = Designation.objects.create(title="Developer", department=dept)
        user = User.objects.create(username="jdoe", first_name="Jane", last_name="Doe", email="jane@example.com")
        self.employee = Employee.objects.create(
            employee_code="ENG-0001", user=user, department=dept, designation=designation,
            date_joined=date(2024, 1, 1), base_salary=Decimal("5000.00"),
        )
        self.leave_type = LeaveType.objects.create(name="Annual", annual_quota_days=20)
        LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type, year=2026,
            allocated_days=Decimal("20"),
        )

    def test_apply_leave_deducts_nothing_until_approved(self):
        service = LeaveService()
        request = service.apply_leave(
            employee=self.employee, leave_type_id=self.leave_type.id,
            start_date=date(2026, 3, 2), end_date=date(2026, 3, 4),
            reason="Trip",
        )
        self.assertEqual(request.status, LeaveRequest.Status.PENDING)
        balance = LeaveBalance.objects.get(employee=self.employee, leave_type=self.leave_type, year=2026)
        self.assertEqual(balance.used_days, Decimal("0"))

    def test_approve_leave_deducts_balance_exactly_once(self):
        service = LeaveService()
        request = service.apply_leave(
            employee=self.employee, leave_type_id=self.leave_type.id,
            start_date=date(2026, 3, 2), end_date=date(2026, 3, 4),
            reason="Trip",
        )
        service.approve_leave(request, approver=self.employee)
        # Calling approve twice must not double-deduct (this was the bug
        # documented in ARCHITECTURE_REFACTOR_REPORT.md).
        with self.assertRaises(BusinessRuleViolation):
            service.approve_leave(request, approver=self.employee)

        balance = LeaveBalance.objects.get(employee=self.employee, leave_type=self.leave_type, year=2026)
        self.assertEqual(balance.used_days, request.days_count)

    def test_overlapping_requests_rejected(self):
        service = LeaveService()
        service.apply_leave(
            employee=self.employee, leave_type_id=self.leave_type.id,
            start_date=date(2026, 3, 2), end_date=date(2026, 3, 4), reason="A",
        )
        with self.assertRaises(ValidationFailure):
            service.apply_leave(
                employee=self.employee, leave_type_id=self.leave_type.id,
                start_date=date(2026, 3, 3), end_date=date(2026, 3, 5), reason="B",
            )

    def test_insufficient_balance_rejected(self):
        service = LeaveService()
        with self.assertRaises(ValidationFailure):
            service.apply_leave(
                employee=self.employee, leave_type_id=self.leave_type.id,
                start_date=date(2026, 1, 1), end_date=date(2026, 2, 1),  # far exceeds 20-day quota
                reason="Too long",
            )
