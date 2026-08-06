from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from employees.models import Employee
from .models import Payroll

User = get_user_model()


class PayrollTests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Finance', code='FIN1')
        self.employee = Employee.objects.create(
            employee_id='EMP700', first_name='Pay', last_name='Roll', email='pay@example.com',
            phone='9990001111', dob=date(1990, 1, 1), gender='male', department=self.dept,
            designation='Accountant', salary=45000, joining_date=date.today(),
        )
        self.hr = User.objects.create_user(username='hr3', email='hr3@example.com', password='Pass1234', role='hr')
        self.client.force_authenticate(user=self.hr)

    def test_net_salary_computed_correctly(self):
        payroll = Payroll.objects.create(
            employee=self.employee, month=7, year=2026,
            basic_salary=45000, allowances=5000, deductions=2000,
        )
        self.assertEqual(payroll.net_salary, 48000)

    def test_create_payroll_via_api(self):
        response = self.client.post('/api/v1/payroll/', {
            'employee': self.employee.id, 'month': 8, 'year': 2026,
            'basic_salary': '45000', 'allowances': '3000', 'deductions': '1000',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_duplicate_month_year_rejected(self):
        Payroll.objects.create(employee=self.employee, month=9, year=2026, basic_salary=45000)
        response = self.client.post('/api/v1/payroll/', {
            'employee': self.employee.id, 'month': 9, 'year': 2026, 'basic_salary': '45000',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_salary_slip_pdf_download(self):
        payroll = Payroll.objects.create(employee=self.employee, month=10, year=2026, basic_salary=45000)
        response = self.client.get(f'/api/v1/payroll/{payroll.id}/salary-slip/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')
