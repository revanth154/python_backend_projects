"""
Module 5: Authentication testing - login, logout, refresh token,
change password, forgot password, and expired/invalid/missing tokens.
"""
from unittest.mock import patch

from django.core import mail
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from employees.tests.factories import make_user


class LoginTests(APITestCase):
    def setUp(self):
        self.user = make_user(username="loginuser", password="StrongPass123!")

    def test_login_with_valid_credentials(self):
        response = self.client.post("/api/v1/auth/login/", {"username": "loginuser", "password": "StrongPass123!"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_with_invalid_credentials(self):
        response = self.client.post("/api/v1/auth/login/", {"username": "loginuser", "password": "wrong"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class LogoutTests(APITestCase):
    def setUp(self):
        self.user = make_user(username="logoutuser")

    def test_logout_requires_refresh_token(self):
        access = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.post("/api/v1/auth/logout/", {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_with_valid_refresh_token(self):
        access = AccessToken.for_user(self.user)
        refresh = RefreshToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.post("/api/v1/auth/logout/", {"refresh": str(refresh)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class RefreshTokenTests(APITestCase):
    def setUp(self):
        self.user = make_user(username="refreshuser")

    def test_refresh_token_returns_new_access_token(self):
        refresh = RefreshToken.for_user(self.user)
        response = self.client.post("/api/v1/auth/refresh/", {"refresh": str(refresh)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_invalid_refresh_token_rejected(self):
        response = self.client.post("/api/v1/auth/refresh/", {"refresh": "not-a-real-token"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ChangePasswordTests(APITestCase):
    def setUp(self):
        self.user = make_user(username="pwuser", password="OldPass123!")

    def authenticate(self):
        access = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def test_change_password_success(self):
        self.authenticate()
        response = self.client.post("/api/v1/auth/change-password/", {
            "old_password": "OldPass123!", "new_password": "NewPass456!",
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass456!"))

    def test_change_password_wrong_old_password(self):
        self.authenticate()
        response = self.client.post("/api/v1/auth/change-password/", {
            "old_password": "WrongOld!", "new_password": "NewPass456!",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_change_password_requires_authentication(self):
        response = self.client.post("/api/v1/auth/change-password/", {
            "old_password": "OldPass123!", "new_password": "NewPass456!",
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ForgotPasswordTests(APITestCase):
    def setUp(self):
        self.user = make_user(username="forgotuser", email="forgot@example.com")

    def test_forgot_password_sends_email_for_existing_user(self):
        response = self.client.post("/api/v1/auth/forgot-password/", {"email": "forgot@example.com"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("forgot@example.com", mail.outbox[0].to)

    def test_forgot_password_does_not_leak_nonexistent_email(self):
        response = self.client.post("/api/v1/auth/forgot-password/", {"email": "nobody@example.com"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    @patch("accounts.views.send_mail")
    def test_forgot_password_uses_send_mail_mock(self, mock_send_mail):
        self.client.post("/api/v1/auth/forgot-password/", {"email": "forgot@example.com"})
        mock_send_mail.assert_called_once()
        _, kwargs = mock_send_mail.call_args
        self.assertEqual(kwargs["recipient_list"], ["forgot@example.com"])


class TokenValidityTests(APITestCase):
    def setUp(self):
        self.user = make_user(username="tokenuser")

    def test_missing_token_rejected(self):
        response = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_invalid_token_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-valid-token")
        response = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_token_rejected(self):
        access = AccessToken.for_user(self.user)
        # Force the token into the past so it is treated as expired.
        access.set_exp(lifetime=__import__("datetime").timedelta(seconds=-1))
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_valid_token_accepted(self):
        access = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
