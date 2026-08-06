from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from departments.models import Department


class DepartmentViewSetTest(APITestCase):

    def setUp(self):

        self.user = User.objects.create_user(
            employee_id="ADM001",
            email="admin@example.com",
            phone="9999999999",
            password="Admin@123",
            first_name="Admin",
            last_name="User",
            role="ADMIN",
        )

        refresh = RefreshToken.for_user(self.user)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}"
        )

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

    def test_get_department_list(self):

        response = self.client.get("/api/v1/departments/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_create_department(self):

        response = self.client.post(
            "/api/v1/departments/",
            {
                "name": "Human Resources",
                "code": "HR001",
                "manager": "Ramesh",
                "description": "HR Department",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        self.assertEqual(
            Department.objects.count(),
            2
        )

    def test_update_department(self):

        response = self.client.put(
            f"/api/v1/departments/{self.department.id}/",
            {
                "name": "IT Updated",
                "code": "IT001",
                "manager": "Subhash",
                "description": "Updated",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        self.department.refresh_from_db()

        self.assertEqual(
            self.department.name,
            "IT Updated"
        )

    def test_delete_department(self):

        response = self.client.delete(
            f"/api/v1/departments/{self.department.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        self.assertEqual(
            Department.objects.count(),
            0
        )

    def test_department_detail(self):

        response = self.client.get(
            f"/api/v1/departments/{self.department.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_search_department(self):

        response = self.client.get(
            "/api/v1/departments/?search=Information"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_filter_department(self):

        response = self.client.get(
            "/api/v1/departments/?code=IT001"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_ordering_department(self):

        Department.objects.create(
            name="Accounts",
            code="ACC001",
            manager="John",
            description="Accounts",
        )

        response = self.client.get(
            "/api/v1/departments/?ordering=name"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_statistics_action(self):

        response = self.client.get(
            "/api/v1/departments/statistics/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

    def test_unauthorized_access(self):

        self.client.credentials()

        response = self.client.get(
            "/api/v1/departments/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )