from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from employees.models import Employee

User = get_user_model()


class DashboardTests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='General', code='GEN')
        Employee.objects.create(
            employee_id='EMP900', first_name='Dash', last_name='Board', email='dash@example.com',
            phone='4564564567', dob=date(1990, 1, 1), gender='male', department=self.dept,
            designation='Analyst', salary=30000, joining_date=date.today(),
        )
        self.user = User.objects.create_user(username='u1', email='u1@example.com', password='Pass1234', role='hr')
        self.client.force_authenticate(user=self.user)

    def test_dashboard_returns_summary(self):
        response = self.client.get('/api/v1/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data['data']
        self.assertEqual(data['total_employees'], 1)
        self.assertEqual(data['departments'], 1)
        self.assertIn('recent_employees', data)
