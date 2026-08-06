from decimal import Decimal
from datetime import date, timedelta

from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from leave_management.models import (
    LeaveType,
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
)


class LeaveTypeModelTest(TestCase):
    """
    Tests for LeaveType model.
    """

    def setUp(self):
        self.leave_type = LeaveType.objects.create(
            name="Casual Leave",
            code="CL",
            annual_quota=12,
            is_paid=True,
        )

    def test_leave_type_created(self):

        self.assertEqual(
            self.leave_type.name,
            "Casual Leave",
        )

        self.assertEqual(
            self.leave_type.code,
            "CL",
        )

        self.assertEqual(
            self.leave_type.annual_quota,
            12,
        )

        self.assertTrue(
            self.leave_type.is_paid
        )

    def test_string_representation(self):

        self.assertEqual(
            str(self.leave_type),
            "Casual Leave (CL)",
        )


class LeaveBalanceModelTest(TestCase):
    """
    Tests for LeaveBalance model.
    """

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Manager",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        self.leave_type = LeaveType.objects.create(
            name="Sick Leave",
            code="SL",
            annual_quota=10,
            is_paid=True,
        )

        self.balance = LeaveBalance.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            year=date.today().year,
            allocated_days=10,
            used_days=Decimal("2.0"),
            remaining_days=Decimal("8.0"),
        )

    def test_leave_balance_created(self):

        self.assertEqual(
            self.balance.employee,
            self.employee,
        )

        self.assertEqual(
            self.balance.leave_type,
            self.leave_type,
        )

    def test_balance_calculation(self):

        self.balance.refresh_from_db()

        self.assertEqual(
            self.balance.remaining_days,
            Decimal("8.0"),
        )

        self.assertEqual(
            self.balance.allocated_days
            - self.balance.used_days,
            self.balance.remaining_days,
        )

    def test_string_representation(self):

        expected = (
            f"{self.employee.employee_id} - "
            f"{self.leave_type.code} "
            f"({date.today().year})"
        )

        self.assertEqual(
            str(self.balance),
            expected,
        )


class LeaveRequestModelTest(TestCase):
    """
    Tests for LeaveRequest model.
    """

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Manager",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        self.leave_type = LeaveType.objects.create(
            name="Casual Leave",
            code="CL",
            annual_quota=12,
            is_paid=True,
        )

        self.leave = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=date.today() + timedelta(days=2),
            end_date=date.today() + timedelta(days=4),
            total_days=Decimal("3.0"),
            reason="Family Function",
            status=LeaveStatus.PENDING_MANAGER,
        )

    def test_leave_request_created(self):

        self.assertEqual(
            self.leave.employee,
            self.employee,
        )

        self.assertEqual(
            self.leave.leave_type,
            self.leave_type,
        )

        self.assertEqual(
            self.leave.status,
            LeaveStatus.PENDING_MANAGER,
        )

        self.assertEqual(
            self.leave.total_days,
            Decimal("3.0"),
        )

    def test_string_representation(self):

        expected = (
            "EMP001 | CL | PENDING_MANAGER"
        )

        self.assertEqual(
            str(self.leave),
            expected,
        )