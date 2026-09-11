"""
Module 2 project layout requires test_forms.py. This project is a pure
DRF API (no Django Forms), so this file covers the equivalent input
-validation layer: DRF Serializers, which perform the same role as
Django Forms for incoming data.
"""
from django.test import TestCase

from employees.serializers import DepartmentSerializer, EmployeeSerializer
from employees.tests.factories import make_department


class EmployeeSerializerValidationTests(TestCase):
    def setUp(self):
        self.department = make_department(name="Serializer Dept", code="SER")

    def test_valid_payload_is_valid(self):
        serializer = EmployeeSerializer(data={
            "employee_id": "SEREMP1", "first_name": "Val", "last_name": "Id",
            "email": "val.id@example.com", "department": self.department.id,
            "salary": "20000.00", "joining_date": "2024-01-01",
        })
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_negative_salary_is_invalid(self):
        serializer = EmployeeSerializer(data={
            "employee_id": "SEREMP2", "first_name": "Neg", "last_name": "Sal",
            "email": "neg.sal@example.com", "department": self.department.id,
            "salary": "-1.00", "joining_date": "2024-01-01",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("salary", serializer.errors)

    def test_invalid_email_format_is_invalid(self):
        serializer = EmployeeSerializer(data={
            "employee_id": "SEREMP3", "first_name": "Bad", "last_name": "Email",
            "email": "not-an-email", "department": self.department.id,
            "salary": "20000.00", "joining_date": "2024-01-01",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

    def test_missing_department_is_invalid(self):
        serializer = EmployeeSerializer(data={
            "employee_id": "SEREMP4", "first_name": "No", "last_name": "Dept",
            "email": "no.dept@example.com", "salary": "20000.00", "joining_date": "2024-01-01",
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn("department", serializer.errors)


class DepartmentSerializerValidationTests(TestCase):
    def test_valid_department_payload(self):
        serializer = DepartmentSerializer(data={"name": "Legal", "code": "LEG"})
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_missing_name_is_invalid(self):
        serializer = DepartmentSerializer(data={"code": "LEG"})
        self.assertFalse(serializer.is_valid())
        self.assertIn("name", serializer.errors)
