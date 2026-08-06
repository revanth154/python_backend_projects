from django.test import TestCase

from departments.models import Department
from employees.serializers import EmployeeSerializer


class EmployeeSerializerTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001"
        )


    def test_valid_employee_serializer(self):

        data = {

            "employee_id": "EMP001",

            "first_name": "Subhash",

            "last_name": "Reddy",

            "email": "subhash@test.com",

            "phone": "9876543210",

            "dob": "2000-01-01",

            "gender": "MALE",

            "department": self.department.id,

            "designation": "Software Engineer",

            "salary": 50000,

            "joining_date": "2026-01-01",

            "status": True
        }


        serializer = EmployeeSerializer(
            data=data
        )


        self.assertTrue(
            serializer.is_valid()
        )


    def test_invalid_salary(self):

        data = {

            "employee_id": "EMP002",

            "first_name": "Test",

            "last_name": "User",

            "email": "test@test.com",

            "phone": "9876543211",

            "dob": "2000-01-01",

            "gender": "MALE",

            "department": self.department.id,

            "designation": "Developer",

            "salary": -100,

            "joining_date": "2026-01-01",

            "status": True

        }


        serializer = EmployeeSerializer(
            data=data
        )


        self.assertFalse(
            serializer.is_valid()
        )


        self.assertIn(
            "salary",
            serializer.errors
        )


    def test_invalid_phone(self):

        data = {

            "employee_id": "EMP003",

            "first_name": "Test",

            "last_name": "User",

            "email": "test2@test.com",

            "phone": "123",

            "dob": "2000-01-01",

            "gender": "MALE",

            "department": self.department.id,

            "designation": "Developer",

            "salary": 50000,

            "joining_date": "2026-01-01",

            "status": True

        }


        serializer = EmployeeSerializer(
            data=data
        )


        self.assertFalse(
            serializer.is_valid()
        )


        self.assertIn(
            "phone",
            serializer.errors
        )