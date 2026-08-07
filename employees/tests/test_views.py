from datetime import date
from django.test import TestCase, Client
from django.urls import reverse
from accounts.models import User
from departments.models import Department
from employees.models import Employee

class EmployeeViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.dept = Department.objects.create(
            name="Engineering",
            description="Eng Dept"
        )
        self.admin_user = User.objects.create_user(
            email="admin@company.local",
            username="admin@company.local",
            employee_id="ADM001",
            role="ADMIN",
            password="testpassword123"
        )
        self.emp = Employee.objects.create(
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

    def test_employee_list_view_authenticated(self):
        self.client.force_login(self.admin_user)
        url = reverse('employees:employee_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "John")
        self.assertContains(response, "Doe")

    def test_employee_detail_view_authenticated(self):
        self.client.force_login(self.admin_user)
        url = reverse('employees:employee_detail', args=[self.emp.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "John")
        self.assertContains(response, "Doe")

    def test_employee_list_view_unauthenticated_redirects(self):
        url = reverse('employees:employee_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302) # Redirect to login
