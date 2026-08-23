from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from apps.authentication.models import User


class DashboardTests(APITestCase):
    def setUp(self):
        self.hr = User.objects.create_user(username="hr1", email="hr1@example.com", password="StrongPass123!", role="HR")
        self.emp = User.objects.create_user(username="emp1", email="emp1@example.com", password="StrongPass123!", role="EMPLOYEE")

    def _auth(self, user):
        resp = self.client.post(reverse("auth-login"), {"username": user.username, "password": "StrongPass123!"})
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + resp.data["access"])

    def test_dashboard_requires_hr(self):
        self._auth(self.emp)
        response = self.client.get(reverse("dashboard-summary"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_accessible_to_hr(self):
        self._auth(self.hr)
        response = self.client.get(reverse("dashboard-summary"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("headcount", response.data["data"])
