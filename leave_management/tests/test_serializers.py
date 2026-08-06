from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from departments.models import Department
from employees.models import Employee
from leave_management.models import LeaveBalance, LeaveType
from leave_management.serializers import LeaveRequestSerializer


class LeaveRequestSerializerTest(TestCase):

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
            used_days=0,
            remaining_days=12,
        )

    def test_serializer_valid(self):

        data = {
            "leave_type": self.leave_type.id,
            "start_date": (
                timezone.now().date() + timedelta(days=2)
            ),
            "end_date": (
                timezone.now().date() + timedelta(days=4)
            ),
            "reason": "Family Function",
        }

        serializer = LeaveRequestSerializer(data=data)

        self.assertTrue(serializer.is_valid())

    def test_serializer_invalid_dates(self):

        data = {
            "leave_type": self.leave_type.id,
            "start_date": (
                timezone.now().date() + timedelta(days=5)
            ),
            "end_date": (
                timezone.now().date() + timedelta(days=2)
            ),
            "reason": "Vacation",
        }

        serializer = LeaveRequestSerializer(data=data)

        self.assertFalse(serializer.is_valid())

    def test_serializer_reason_required(self):

        data = {
            "leave_type": self.leave_type.id,
            "start_date": (
                timezone.now().date() + timedelta(days=2)
            ),
            "end_date": (
                timezone.now().date() + timedelta(days=4)
            ),
            "reason": "",
        }

        serializer = LeaveRequestSerializer(data=data)

        self.assertFalse(serializer.is_valid())