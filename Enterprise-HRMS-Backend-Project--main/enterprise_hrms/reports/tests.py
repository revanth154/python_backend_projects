from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from employees.models import Employee

User = get_user_model()


class ReportsTests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Reports', code='REP')
        Employee.objects.create(
            employee_id='EMP950', first_name='Rep', last_name='Ort', email='rep@example.com',
            phone='7897897890', dob=date(1990, 1, 1), gender='male', department=self.dept,
            designation='Analyst', salary=35000, joining_date=date.today(),
        )
        self.hr = User.objects.create_user(username='hr5', email='hr5@example.com', password='Pass1234', role='hr')
        self.client.force_authenticate(user=self.hr)

    def test_employee_report_csv(self):
        response = self.client.get('/api/v1/reports/employee/?export=csv')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'text/csv')

    def test_department_report_excel(self):
        response = self.client.get('/api/v1/reports/department/?export=excel')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_attendance_report_pdf(self):
        response = self.client.get('/api/v1/reports/attendance/?export=pdf')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_reports_require_hr_or_admin(self):
        employee_user = User.objects.create_user(username='emp3', email='emp3@example.com', password='Pass1234', role='employee')
        self.client.force_authenticate(user=employee_user)
        response = self.client.get('/api/v1/reports/employee/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
