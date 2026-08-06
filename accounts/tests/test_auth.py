from rest_framework.test import APITestCase
from rest_framework import status

from accounts.models import User


class AuthenticationTest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            employee_id="EMP001",
            email="test@example.com",
            password="Test@12345",
            first_name="Test",
            last_name="User",
            phone="9876543210",
            role="EMPLOYEE",
        )

    def test_login_success(self):

        response = self.client.post(
            "/api/v1/auth/login/",
            {
                "email": "test@example.com",
                "password": "Test@12345",
            },
            format="json",
        )

        print("\nLogin Success Response:", response.data)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn(
            "access",
            response.data,
        )

        self.assertIn(
            "refresh",
            response.data,
        )

    def test_login_invalid_password(self):

        response = self.client.post(
            "/api/v1/auth/login/",
            {
                "email": "test@example.com",
                "password": "wrongpassword",
            },
            format="json",
        )

        print("\nInvalid Login Response:", response.data)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_register_user(self):

        payload = {
            "employee_id": "EMP002",
            "email": "newuser@example.com",
            "password": "Newpass@123",
            "confirm_password": "Newpass@123",
            "first_name": "New",
            "last_name": "User",
            "phone": "9876543211",
            "role": "EMPLOYEE",
        }

        response = self.client.post(
            "/api/v1/auth/register/",
            payload,
            format="json",
        )

        print("\n===================================")
        print("Registration Status:", response.status_code)
        print("Registration Response:", response.data)
        print("===================================\n")

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            response.data["success"]
        )

        self.assertEqual(
            response.data["data"]["email"],
            payload["email"],
        )

        self.assertTrue(
            User.objects.filter(
                email=payload["email"]
            ).exists()
        )