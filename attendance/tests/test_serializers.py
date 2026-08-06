from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from attendance.models import Attendance
from attendance.serializers import AttendanceSerializer


class AttendanceSerializerTest(TestCase):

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

        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date="2026-07-23",
            check_in="09:00:00",
            check_out="18:00:00",
            status="PRESENT",
        )

    def test_serializer_contains_expected_fields(self):

        data = AttendanceSerializer(
            self.attendance
        ).data

        expected_fields = {
            "id",
            "employee",
            "employee_name",
            "date",
            "check_in",
            "check_out",
            "status",
            "created_at",
            "updated_at",
        }

        self.assertEqual(
            set(data.keys()),
            expected_fields,
        )

    def test_serializer_data(self):

        serializer = AttendanceSerializer(
            self.attendance
        )

        self.assertEqual(
            serializer.data["employee"],
            self.employee.id,
        )

        self.assertEqual(
            serializer.data["employee_name"],
            "Subhash",
        )

        self.assertEqual(
            serializer.data["date"],
            "2026-07-23",
        )

        self.assertEqual(
            serializer.data["check_in"],
            "09:00:00",
        )

        self.assertEqual(
            serializer.data["check_out"],
            "18:00:00",
        )

        self.assertEqual(
            serializer.data["status"],
            "PRESENT",
        )

    def test_serializer_valid_data(self):

        data = {
            "employee": self.employee.id,
            "date": "2026-07-24",
            "check_in": "09:00:00",
            "check_out": "18:00:00",
            "status": "PRESENT",
        }

        serializer = AttendanceSerializer(
            data=data
        )

        self.assertTrue(
            serializer.is_valid()
        )

    def test_serializer_invalid_checkout_time(self):

        data = {
            "employee": self.employee.id,
            "date": "2026-07-24",
            "check_in": "18:00:00",
            "check_out": "09:00:00",
            "status": "PRESENT",
        }

        serializer = AttendanceSerializer(
            data=data
        )

        self.assertFalse(
            serializer.is_valid()
        )

        self.assertIn(
            "non_field_errors",
            serializer.errors,
        )