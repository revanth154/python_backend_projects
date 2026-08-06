from rest_framework.test import APITestCase
from rest_framework import status

from django.urls import reverse

from accounts.models import User
from departments.models import Department
from employees.models import Employee


class EmployeeAPITest(APITestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            email="admin@test.com",
            password="password123",
            role="ADMIN"
        )

        self.client.force_authenticate(
            user=self.user
        )

        self.department = Department.objects.create(
            name="IT",
            code="IT001"
        )


    def test_create_employee(self):

        url = "/api/v1/employees/"

        data = {
            "employee_id":"EMP001",
            "first_name":"John",
            "last_name":"Smith",
            "email":"john@test.com",
            "phone":"9876543210",
            "dob":"1998-01-01",
            "gender":"MALE",
            "department":self.department.id,
            "designation":"Developer",
            "salary":50000,
            "joining_date":"2025-01-01",
            "status":True
        }


        response = self.client.post(
            url,
            data,
            format="json"
        )


        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )


    def test_employee_list(self):

        url="/api/v1/employees/"

        response=self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )