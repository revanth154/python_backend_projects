from django.test import TestCase

from departments.models import Department
from employees.models import Employee


class EmployeeModelTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="IT",
            code="IT001"
        )


    def test_employee_creation(self):

        employee = Employee.objects.create(

            employee_id="EMP001",

            first_name="Subhash",

            last_name="Reddy",

            email="subhash@test.com",

            phone="9876543210",

            dob="2000-01-01",

            gender="MALE",

            department=self.department,

            designation="Developer",

            salary=50000,

            joining_date="2025-01-01"
        )


        self.assertEqual(
            employee.employee_id,
            "EMP001"
        )

        self.assertEqual(
            employee.department.name,
            "IT"
        )