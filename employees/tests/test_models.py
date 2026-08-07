from datetime import date, timedelta
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from employees.models import Employee
from departments.models import Department

class DepartmentModelTest(TestCase):
    def test_department_creation(self):
        dept = Department.objects.create(
            name="HR",
            description="Human Resources department"
        )
        self.assertEqual(dept.name, "HR")
        self.assertEqual(dept.description, "Human Resources department")
        self.assertEqual(str(dept), "HR")

    def test_duplicate_department_prevention(self):
        Department.objects.create(name="HR", description="HR 1")
        with self.assertRaises(IntegrityError):
            Department.objects.create(name="HR", description="HR 2")


class EmployeeModelTest(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(
            name="Engineering",
            description="Engineering department"
        )

    def test_employee_creation(self):
        emp = Employee.objects.create(
            employee_id="EMP5001",
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="1234567890",
            salary=500000.00,
            joining_date=date.today(),
            designation="Developer",
            department=self.dept,
            status="active"
        )
        self.assertEqual(emp.employee_id, "EMP5001")
        self.assertEqual(emp.first_name, "John")
        self.assertEqual(emp.last_name, "Doe")
        self.assertEqual(emp.email, "john.doe@example.com")
        self.assertEqual(emp.phone, "1234567890")
        self.assertEqual(emp.salary, 500000.00)
        self.assertEqual(emp.joining_date, date.today())
        self.assertEqual(emp.designation, "Developer")
        self.assertEqual(emp.department, self.dept)
        self.assertEqual(emp.status, "active")
        self.assertEqual(str(emp), "John")

    def test_unique_employee_id(self):
        Employee.objects.create(
            employee_id="EMP5001",
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="1234567890",
            salary=500000.00,
            joining_date=date.today(),
            designation="Developer",
            department=self.dept,
            status="active"
        )
        with self.assertRaises(ValidationError):
            Employee.objects.create(
                employee_id="EMP5001", # Duplicate id
                first_name="Jane",
                last_name="Smith",
                email="jane.smith@example.com",
                phone="0987654321",
                salary=450000.00,
                joining_date=date.today(),
                designation="Designer",
                department=self.dept,
                status="active"
            )

    def test_email_uniqueness(self):
        Employee.objects.create(
            employee_id="EMP5001",
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="1234567890",
            salary=500000.00,
            joining_date=date.today(),
            designation="Developer",
            department=self.dept,
            status="active"
        )
        with self.assertRaises(ValidationError):
            Employee.objects.create(
                employee_id="EMP5002",
                first_name="Jane",
                last_name="Smith",
                email="john.doe@example.com", # Duplicate email
                phone="0987654321",
                salary=450000.00,
                joining_date=date.today(),
                designation="Designer",
                department=self.dept,
                status="active"
            )

    def test_salary_validation_negative(self):
        emp = Employee(
            employee_id="EMP5001",
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="1234567890",
            salary=-100.00, # Negative salary
            joining_date=date.today(),
            designation="Developer",
            department=self.dept,
            status="active"
        )
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_salary_validation_minimum(self):
        emp = Employee(
            employee_id="EMP5001",
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="1234567890",
            salary=399999.00, # Below 400000 minimum
            joining_date=date.today(),
            designation="Developer",
            department=self.dept,
            status="active"
        )
        with self.assertRaises(ValidationError):
            emp.full_clean()

    def test_joining_date_validation_future(self):
        future_date = date.today() + timedelta(days=1)
        emp = Employee(
            employee_id="EMP5001",
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="1234567890",
            salary=500000.00,
            joining_date=future_date, # Future date
            designation="Developer",
            department=self.dept,
            status="active"
        )
        with self.assertRaises(ValidationError):
            emp.full_clean()