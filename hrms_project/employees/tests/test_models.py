"""
Module 2 / Practical Task 1: model-level tests for Employee & Department.
"""
from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from employees.tests.factories import make_department, make_employee


class EmployeeModelTests(TestCase):
    def test_employee_creation(self):
        emp = make_employee(employee_id="EMP0001")
        self.assertEqual(emp.employee_id, "EMP0001")
        self.assertTrue(emp.is_active)
        self.assertEqual(str(emp), f"EMP0001 - {emp.first_name} {emp.last_name}")

    def test_employee_id_must_be_unique(self):
        make_employee(employee_id="EMP0001")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                make_employee(employee_id="EMP0001")

    def test_email_must_be_unique(self):
        make_employee(email="dupe@example.com")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                make_employee(email="dupe@example.com")

    def test_salary_cannot_be_negative(self):
        dept = make_department()
        emp = make_employee(department=dept, salary=-100)
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_salary_zero_is_valid(self):
        emp = make_employee(salary=0)
        emp.full_clean()  # should not raise

    def test_joining_date_cannot_be_in_future(self):
        emp = make_employee(joining_date=date.today() + timedelta(days=5))
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_joining_date_today_is_valid(self):
        emp = make_employee(joining_date=date.today())
        emp.full_clean()  # should not raise


class DepartmentModelTests(TestCase):
    def test_department_creation(self):
        dept = make_department(name="Engineering", code="ENG")
        self.assertEqual(dept.name, "Engineering")
        self.assertEqual(str(dept), "Engineering")

    def test_duplicate_department_name_prevented(self):
        make_department(name="Engineering", code="ENG1")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                make_department(name="Engineering", code="ENG2")

    def test_duplicate_department_code_prevented(self):
        make_department(name="Eng A", code="ENG")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                make_department(name="Eng B", code="ENG")
