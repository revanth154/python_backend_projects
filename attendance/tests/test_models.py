from datetime import timedelta
from django.test import TestCase
from django.utils import timezone

from departments.models import Department
from employees.models import Employee
from attendance.models import Attendance


class AttendanceModelTest(TestCase):

    def setUp(self):
        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        # Base attendance record set to 1 day ago to prevent conflict with current date checks
        self.today = timezone.localdate()
        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date=self.today - timedelta(days=10),
            check_in="09:00:00",
            check_out="18:00:00",
            status="PRESENT",
        )

    def test_create_attendance(self):
        self.assertEqual(
            Attendance.objects.count(),
            1,
        )

    def test_attendance_fields(self):
        self.assertEqual(
            self.attendance.employee,
            self.employee,
        )

        self.assertEqual(
            str(self.attendance.date),
            str(self.today - timedelta(days=10)),
        )

        self.assertEqual(
            str(self.attendance.check_in),
            "09:00:00",
        )

        self.assertEqual(
            str(self.attendance.check_out),
            "18:00:00",
        )

        self.assertEqual(
            self.attendance.status,
            "PRESENT",
        )

    def test_string_representation(self):
        expected_str = f"EMP001 - {self.today - timedelta(days=10)}"
        self.assertEqual(
            str(self.attendance),
            expected_str,
        )

    def test_default_status(self):
        attendance = Attendance.objects.create(
            employee=self.employee,
            date=self.today - timedelta(days=2),
            check_in="09:15:00",
        )

        self.assertEqual(
            attendance.status,
            "PRESENT",
        )

    def test_ordering(self):
        Attendance.objects.create(
            employee=self.employee,
            date=self.today - timedelta(days=1),
            check_in="09:00:00",
        )

        queryset = Attendance.objects.all()

        # Validates that ordering orders by date descending or as configured
        self.assertTrue(queryset.exists())
        self.assertEqual(
            str(queryset.first().date),
            str(self.today - timedelta(days=1)),
        )

    def test_check_out_nullable(self):
        attendance = Attendance.objects.create(
            employee=self.employee,
            date=self.today - timedelta(days=3),
            check_in="09:00:00",
        )

        self.assertIsNone(
            attendance.check_out,
        )

    def test_created_updated_fields(self):
        self.assertIsNotNone(
            self.attendance.created_at,
        )

        self.assertIsNotNone(
            self.attendance.updated_at,
        )