from django.test import TestCase
from django.core.exceptions import ValidationError
from datetime import date
from django.utils import timezone
from departments.models import Department
from employees.models import Employee
from attendance.models import Attendance


class AttendanceBusinessRuleTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="Engineering",
            code="ENG",
            manager="Admin"
        )


        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Test",
            last_name="User",
            email="test@gmail.com",
            phone="9999999999",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Developer",
            salary=50000,
            joining_date="2025-01-01"
        )


    def test_future_date_validation(self):

        attendance = Attendance(
            employee=self.employee,
            date="2030-01-01",
            check_in="09:00"
        )


        with self.assertRaises(ValidationError):
            attendance.full_clean()



    def test_working_hours_calculation(self):

        attendance = Attendance.objects.create(
            employee=self.employee,
            date=timezone.localdate(),
            check_in="09:00",
            check_out="18:00"
        )


        self.assertEqual(
            attendance.working_hours,
            9
        )


    def test_overtime_calculation(self):

        attendance = Attendance.objects.create(
            employee=self.employee,
            date="2026-07-24",
            check_in="08:00",
            check_out="19:00"
        )


        self.assertEqual(
            attendance.overtime_hours,
            3
        )