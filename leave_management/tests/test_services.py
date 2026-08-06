from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from departments.models import Department
from employees.models import Employee

from leave_management.models import (
    LeaveType,
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
)

from leave_management.services import LeaveService


class LeaveServiceTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="IT",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@test.com",
            phone="9876543210",
            dob="2001-01-01",
            gender="MALE",
            department=self.department,
            designation="Software Engineer",
            salary=50000,
            joining_date="2026-01-01",
        )

        self.leave_type = LeaveType.objects.create(
            name="Casual Leave",
            code="CL",
            annual_quota=12,
        )

        LeaveBalance.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            year=timezone.now().year,
            allocated_days=12,
            used_days=Decimal("0.0"),
            remaining_days=Decimal("12.0"),
        )

    def test_calculate_leave_days(self):

        days = LeaveService.calculate_leave_days(
            timezone.now().date() + timedelta(days=1),
            timezone.now().date() + timedelta(days=5),
        )

        self.assertEqual(days, Decimal("5"))

    def test_initialize_leave_balance(self):

        LeaveBalance.objects.all().delete()

        LeaveService.initialize_leave_balance(
            self.employee
        )

        self.assertEqual(
            LeaveBalance.objects.count(),
            1,
        )

    def test_apply_leave(self):

        leave = LeaveService.apply_leave(
            employee=self.employee,
            validated_data={
                "leave_type": self.leave_type,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Family Function",
            },
        )

        self.assertEqual(
            leave.status,
            LeaveStatus.PENDING_MANAGER,
        )

    def test_duplicate_leave(self):

        LeaveService.apply_leave(
            employee=self.employee,
            validated_data={
                "leave_type": self.leave_type,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Vacation",
            },
        )

        with self.assertRaises(ValidationError):

            LeaveService.apply_leave(
                employee=self.employee,
                validated_data={
                    "leave_type": self.leave_type,
                    "start_date": timezone.now().date() + timedelta(days=3),
                    "end_date": timezone.now().date() + timedelta(days=5),
                    "reason": "Another Leave",
                },
            )

    def test_manager_approve(self):

        leave = LeaveService.apply_leave(
            employee=self.employee,
            validated_data={
                "leave_type": self.leave_type,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Vacation",
            },
        )

        LeaveService.approve_leave(
            leave,
            "Approved",
        )

        leave.refresh_from_db()

        self.assertEqual(
            leave.status,
            LeaveStatus.PENDING_HR,
        )

    def test_hr_final_approval(self):

        leave = LeaveService.apply_leave(
            employee=self.employee,
            validated_data={
                "leave_type": self.leave_type,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Vacation",
            },
        )

        LeaveService.approve_leave(leave)

        LeaveService.final_approve(
            leave,
            "Approved",
        )

        leave.refresh_from_db()

        self.assertEqual(
            leave.status,
            LeaveStatus.APPROVED,
        )

        balance = LeaveBalance.objects.get(
            employee=self.employee,
            leave_type=self.leave_type,
        )

        self.assertEqual(
            balance.used_days,
            Decimal("3.0"),
        )

    def test_reject_leave(self):

        leave = LeaveService.apply_leave(
            employee=self.employee,
            validated_data={
                "leave_type": self.leave_type,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Vacation",
            },
        )

        LeaveService.reject_leave(
            leave,
            "Rejected",
        )

        leave.refresh_from_db()

        self.assertEqual(
            leave.status,
            LeaveStatus.REJECTED,
        )

    def test_cancel_leave(self):

        leave = LeaveService.apply_leave(
            employee=self.employee,
            validated_data={
                "leave_type": self.leave_type,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Vacation",
            },
        )

        LeaveService.approve_leave(leave)

        LeaveService.final_approve(leave)

        LeaveService.cancel_leave(leave)

        leave.refresh_from_db()

        self.assertEqual(
            leave.status,
            LeaveStatus.CANCELLED,
        )