from datetime import date
from django.test import TestCase
from departments.models import Department
from employees.models import Employee
from services.employee_service import EmployeeService

class EmployeeServiceTest(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(
            name="Engineering",
            description="Eng Dept"
        )
        self.dept_sales = Department.objects.create(
            name="Sales",
            description="Sales Dept"
        )
        self.emp1 = Employee.objects.create(
            employee_id="EMP5001",
            first_name="Alice",
            last_name="Smith",
            email="alice@example.com",
            phone="1234567890",
            salary=500000.00,
            joining_date=date.today(),
            designation="Developer",
            department=self.dept,
            status="active"
        )
        self.emp2 = Employee.objects.create(
            employee_id="EMP5002",
            first_name="Bob",
            last_name="Jones",
            email="bob@example.com",
            phone="0987654321",
            salary=450000.00,
            joining_date=date.today(),
            designation="Sales Executive",
            department=self.dept_sales,
            status="inactive"
        )

    def test_get_employee_queryset_all(self):
        qs = EmployeeService.get_employee_queryset({})
        self.assertEqual(qs.count(), 2)

    def test_get_employee_queryset_filter_search(self):
        qs = EmployeeService.get_employee_queryset({'search': 'Alice'})
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.emp1)

    def test_get_employee_queryset_filter_department(self):
        # By digit id
        qs = EmployeeService.get_employee_queryset({'department': str(self.dept_sales.id)})
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.emp2)

        # By department name search
        qs_name = EmployeeService.get_employee_queryset({'department': 'Engineering'})
        self.assertEqual(qs_name.count(), 1)
        self.assertEqual(qs_name.first(), self.emp1)

    def test_get_employee_queryset_filter_status(self):
        qs = EmployeeService.get_employee_queryset({'status': 'inactive'})
        self.assertEqual(qs.count(), 1)
        self.assertEqual(qs.first(), self.emp2)

    def test_get_employee_detail(self):
        emp = EmployeeService.get_employee_detail(self.emp1.pk)
        self.assertEqual(emp, self.emp1)
