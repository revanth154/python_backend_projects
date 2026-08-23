from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from .models import User


class AuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="jdoe", email="jdoe@example.com", password="StrongPass123!", role="EMPLOYEE"
        )

    def test_register(self):
        url = reverse("auth-register")
        data = {"username": "newuser", "email": "new@example.com", "password": "StrongPass123!"}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_login(self):
        url = reverse("auth-login")
        response = self.client.post(url, {"username": "jdoe", "password": "StrongPass123!"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_login_invalid_credentials(self):
        url = reverse("auth-login")
        response = self.client.post(url, {"username": "jdoe", "password": "wrong"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_requires_auth(self):
        url = reverse("auth-me")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
