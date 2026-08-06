from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll


class PayrollViewTest(APITestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        self.user = User.objects.create_user(
            employee_id="ADM001",
            email="admin@example.com",
            phone="9999999999",
            password="Test@123",
            first_name="Admin",
            last_name="User",
            role="ADMIN",
        )

        self.client.force_authenticate(self.user)

        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
        )

    def test_list_payrolls(self):

        response = self.client.get(
            reverse("payroll-list")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_retrieve_payroll(self):

        response = self.client.get(
            reverse(
                "payroll-detail",
                args=[self.payroll.id],
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_create_payroll(self):

        data = {
            "employee": self.employee.id,
            "month": 8,
            "year": 2026,
            "basic_salary": "60000.00",
            "allowances": "6000.00",
            "deductions": "2000.00",
            "net_salary": "64000.00",
        }

        response = self.client.post(
            reverse("payroll-list"),
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_update_payroll(self):

        data = {
            "employee": self.employee.id,
            "month": 7,
            "year": 2026,
            "basic_salary": "70000.00",
            "allowances": "7000.00",
            "deductions": "3000.00",
            "net_salary": "74000.00",
        }

        response = self.client.put(
            reverse(
                "payroll-detail",
                args=[self.payroll.id],
            ),
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_delete_payroll(self):

        response = self.client.delete(
            reverse(
                "payroll-detail",
                args=[self.payroll.id],
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )