from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from .models import Employee

User = get_user_model()


class EmployeeModelTests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Engineering', code='ENG')

    def test_employee_creation_and_full_name(self):
        emp = Employee.objects.create(
            employee_id='EMP001', first_name='Jane', last_name='Doe',
            email='jane@example.com', phone='1111111111', dob=date(1990, 1, 1),
            gender='female', department=self.dept, designation='Engineer',
            salary=50000, joining_date=date.today(),
        )
        self.assertEqual(emp.full_name, 'Jane Doe')
        self.assertEqual(str(emp), 'EMP001 - Jane Doe')

    def test_duplicate_employee_id_rejected_at_db_level(self):
        Employee.objects.create(
            employee_id='EMP002', first_name='A', last_name='B', email='a@example.com',
            phone='2222222222', dob=date(1990, 1, 1), gender='male', department=self.dept,
            designation='Dev', salary=40000, joining_date=date.today(),
        )
        with self.assertRaises(Exception):
            Employee.objects.create(
                employee_id='EMP002', first_name='C', last_name='D', email='c@example.com',
                phone='3333333333', dob=date(1990, 1, 1), gender='male', department=self.dept,
                designation='Dev', salary=40000, joining_date=date.today(),
            )


class EmployeeAPITests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Sales', code='SLS')
        self.admin = User.objects.create_user(username='admin1', email='admin1@example.com', password='Pass1234', role='admin')
        self.client.force_authenticate(user=self.admin)

    def test_create_employee(self):
        url = '/api/v1/employees/'
        data = {
            'employee_id': 'EMP100', 'first_name': 'John', 'last_name': 'Smith',
            'email': 'john@example.com', 'phone': '5555555555', 'dob': '1992-05-05',
            'gender': 'male', 'department': self.dept.id, 'designation': 'Sales Rep',
            'salary': '30000.00', 'joining_date': '2023-01-01', 'status': 'active',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_salary_must_be_positive(self):
        url = '/api/v1/employees/'
        data = {
            'employee_id': 'EMP101', 'first_name': 'Neg', 'last_name': 'Salary',
            'email': 'neg@example.com', 'phone': '6666666666', 'dob': '1992-05-05',
            'gender': 'male', 'department': self.dept.id, 'designation': 'Sales Rep',
            'salary': '-5.00', 'joining_date': '2023-01-01', 'status': 'active',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/v1/employees/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
