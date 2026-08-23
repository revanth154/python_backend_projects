from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from apps.authentication.models import User


class NotificationAPITests(APITestCase):
    """
    Basic CRUD + permission smoke tests for the notifications module.
    Extend with module-specific business-rule tests.
    """

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_notifications", email="admin_notifications@example.com",
            password="StrongPass123!", role="ADMIN"
        )
        self.employee = User.objects.create_user(
            username="emp_notifications", email="emp_notifications@example.com",
            password="StrongPass123!", role="EMPLOYEE"
        )

    def _auth(self, user):
        url = reverse("auth-login")
        resp = self.client.post(url, {"username": user.username, "password": "StrongPass123!"})
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + resp.data["access"])

    def test_list_requires_authentication(self):
        url = reverse("notifications-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_authenticated(self):
        self._auth(self.employee)
        url = reverse("notifications-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_write_denied_for_employee(self):
        self._auth(self.employee)
        url = reverse("notifications-list")
        response = self.client.post(url, {})
        self.assertIn(response.status_code, (status.HTTP_403_FORBIDDEN, status.HTTP_400_BAD_REQUEST))
