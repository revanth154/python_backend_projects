import datetime
import re
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.core import mail
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from accounts.models import User
from employees.models import Employee
from departments.models import Department
from unittest.mock import patch

# Force Celery eager mode during testing to prevent connection attempts to Redis broker
from company_portal.celery import app as celery_app
celery_app.conf.update(
    task_always_eager=True,
    task_eager_propagates=True,
)

class AuthenticationAPITest(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test execution stability
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        self.dept = Department.objects.create(
            name="Engineering",
            description="Eng Dept"
        )
        self.user = User.objects.create_user(
            email="emp@company.local",
            username="emp@company.local",
            employee_id="EMP1001",
            role="EMPLOYEE",
            password="testpassword123",
            first_name="John",
            last_name="Doe"
        )
        self.employee = Employee.objects.create(
            employee_id="EMP1001",
            first_name="John",
            last_name="Doe",
            email="emp@company.local",
            phone="1234567890",
            salary=500000.00,
            joining_date="2026-01-01",
            designation="Developer",
            department=self.dept,
            status="active"
        )

    def tearDown(self):
        self.throttle_patcher.stop()

    # ================= LOGIN TESTS =================
    def test_api_login_success(self):
        url = reverse('api_login')
        data = {"email": "emp@company.local", "password": "testpassword123"}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('access', response.data['data'])
        self.assertIn('refresh', response.data['data'])

    def test_api_login_invalid(self):
        url = reverse('api_login')
        data = {"email": "emp@company.local", "password": "wrongpassword"}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_api_login_inactive(self):
        self.user.is_active = False
        self.user.save()
        url = reverse('api_login')
        data = {"email": "emp@company.local", "password": "testpassword123"}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ================= LOGOUT TESTS =================
    def test_api_logout_success(self):
        # login first to get refresh token
        login_url = reverse('api_login')
        login_data = {"email": "emp@company.local", "password": "testpassword123"}
        login_response = self.client.post(login_url, login_data, format='json')
        access_token = login_response.data['data']['access']
        refresh_token = login_response.data['data']['refresh']

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        logout_url = reverse('api_logout')
        logout_data = {"refresh": refresh_token}
        response = self.client.post(logout_url, logout_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

        # verifying token is blacklisted by trying to refresh with it
        refresh_url = reverse('api_refresh')
        refresh_data = {"refresh": refresh_token}
        # clear credentials because refresh doesn't require authentication
        self.client.credentials()
        refresh_response = self.client.post(refresh_url, refresh_data, format='json')
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_api_logout_missing_token(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('api_logout')
        response = self.client.post(url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_api_logout_invalid_token(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('api_logout')
        response = self.client.post(url, {"refresh": "invalid_refresh_token"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ================= REFRESH TOKEN TESTS =================
    def test_api_refresh_success(self):
        login_url = reverse('api_login')
        login_data = {"email": "emp@company.local", "password": "testpassword123"}
        login_response = self.client.post(login_url, login_data, format='json')
        refresh_token = login_response.data['data']['refresh']

        url = reverse('api_refresh')
        data = {"refresh": refresh_token}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('access', response.data['data'])

    def test_api_refresh_invalid(self):
        url = reverse('api_refresh')
        data = {"refresh": "invalid_refresh_token"}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_api_refresh_missing(self):
        url = reverse('api_refresh')
        response = self.client.post(url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ================= CHANGE PASSWORD TESTS =================
    def test_api_change_password_success(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('api_change_password')
        data = {
            "old_password": "testpassword123",
            "new_password": "newSecurePassword123!"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

        # Verify old password no longer works for login
        self.client.credentials()
        login_url = reverse('api_login')
        login_data = {"email": "emp@company.local", "password": "testpassword123"}
        login_response = self.client.post(login_url, login_data, format='json')
        self.assertEqual(login_response.status_code, status.HTTP_401_UNAUTHORIZED)

        # Verify new password works
        login_data["password"] = "newSecurePassword123!"
        login_response_new = self.client.post(login_url, login_data, format='json')
        self.assertEqual(login_response_new.status_code, status.HTTP_200_OK)

    def test_api_change_password_invalid(self):
        self.client.force_authenticate(user=self.user)
        url = reverse('api_change_password')
        data = {
            "old_password": "wrongoldpassword",
            "new_password": "newSecurePassword123!"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ================= FORGOT/RESET PASSWORD TESTS =================
    def test_api_forgot_and_reset_password_flow(self):
        # 1. Trigger forgot password
        mail.outbox = []
        forgot_url = reverse('api_forgot_password')
        data_forgot = {"email": "emp@company.local"}
        response_forgot = self.client.post(forgot_url, data_forgot, format='json')
        self.assertEqual(response_forgot.status_code, status.HTTP_200_OK)
        self.assertTrue(response_forgot.data['success'])

        # Verify reset email was sent
        self.assertEqual(len(mail.outbox), 1)
        email_body = mail.outbox[0].body
        
        # Extract reset token/code
        token_match = re.search(r'reset your password:\n\n([a-zA-Z0-9_-]+)\n\n', email_body)
        self.assertTrue(token_match)
        reset_token = token_match.group(1)

        # 2. Reset password using the code
        reset_url = reverse('api_reset_password')
        data_reset = {
            "token": reset_token,
            "new_password": "resetSecurePassword123!"
        }
        response_reset = self.client.post(reset_url, data_reset, format='json')
        self.assertEqual(response_reset.status_code, status.HTTP_200_OK)
        self.assertTrue(response_reset.data['success'])

        # Verify login with reset password works
        login_url = reverse('api_login')
        login_data = {
            "email": "emp@company.local",
            "password": "resetSecurePassword123!"
        }
        login_response = self.client.post(login_url, login_data, format='json')
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

    def test_api_reset_password_invalid_token(self):
        reset_url = reverse('api_reset_password')
        data_reset = {
            "token": "invalid_reset_token",
            "new_password": "resetSecurePassword123!"
        }
        response_reset = self.client.post(reset_url, data_reset, format='json')
        self.assertEqual(response_reset.status_code, status.HTTP_400_BAD_REQUEST)

    # ================= TOKEN VALIDATION TESTS (Expired, Invalid, Missing) =================
    def test_token_missing(self):
        # Accessing protected resource (profile) without token
        url = reverse('profile-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.data['message'], "Authentication Failed")

    def test_token_invalid(self):
        # Accessing protected resource (profile) with invalid token
        url = reverse('profile-v1')
        self.client.credentials(HTTP_AUTHORIZATION='Bearer invalid_access_token_value')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_expired(self):
        # Accessing protected resource (profile) with an expired token
        url = reverse('profile-v1')
        
        # Generate expired token
        t = AccessToken.for_user(self.user)
        t.set_exp(lifetime=-datetime.timedelta(days=1))
        expired_token = str(t)
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired_token}')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
