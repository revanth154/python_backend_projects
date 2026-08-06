from datetime import date

from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from employees.services import EmployeeService


class EmployeeServiceTest(TestCase):

    def setUp(self):
        self.department = Department.objects.create(
            name="IT"
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob=date(2000, 1, 1),
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000.00,
            joining_date=date(2025, 1, 1),
            status=True,
        )

    def test_get_all_employees(self):
        employees = EmployeeService.get_all_employees()

        self.assertEqual(employees.count(), 1)
        self.assertEqual(employees.first().employee_id, "EMP001")
        self.assertEqual(employees.first().first_name, "Subhash")