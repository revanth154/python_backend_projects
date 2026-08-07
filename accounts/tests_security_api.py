import tempfile
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from PIL import Image

from employees.models import Employee
from departments.models import Department
from accounts.models import SecurityLog

User = get_user_model()

class HRMSSecurityAPITests(APITestCase):

    def setUp(self):
        # Clear cache for clean test runs
        cache.clear()
        
        # Create department
        self.department = Department.objects.create(
            name="Engineering",
            description="Software Engineering Department"
        )
        
        # Create test users
        self.admin_user = User.objects.create_user(  # type: ignore
            email="admin@company.local",
            password="SecurePassword123!",
            employee_id="EMP00001",
            role="ADMIN",
            first_name="Admin",
            last_name="User"
        )
        
        self.employee_user = User.objects.create_user(  # type: ignore
            email="employee@company.local",
            password="SecurePassword123!",
            employee_id="EMP00002",
            role="EMPLOYEE",
            first_name="Employee",
            last_name="User"
        )
        
        # Ensure employee profile exists for the users to match DB constraints
        self.admin_employee = Employee.objects.filter(employee_id="EMP00001").first()
        self.employee_employee = Employee.objects.filter(employee_id="EMP00002").first()

    def test_jwt_login_success(self):
        url = reverse('api_login')
        data = {
            "email": "employee@company.local",
            "password": "SecurePassword123!"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data["data"])
        self.assertIn("refresh", response.data["data"])
        
        # Verify login security log is created
        logs = SecurityLog.objects.filter(user=self.employee_user, action="Login Success")
        self.assertTrue(logs.exists())

    def test_jwt_login_failure(self):
        url = reverse('api_login')
        data = {
            "email": "employee@company.local",
            "password": "WrongPassword"
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        # Verify failure security log
        logs = SecurityLog.objects.filter(action="Login Failure")
        self.assertTrue(logs.exists())

    def test_jwt_logout_and_blacklisting(self):
        # Log in to get tokens
        url_login = reverse('api_login')
        login_response = self.client.post(url_login, {
            "email": "employee@company.local",
            "password": "SecurePassword123!"
        })
        access_token = login_response.data["data"]["access"]
        refresh_token = login_response.data["data"]["refresh"]

        # Logout with token
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        url_logout = reverse('api_logout')
        response = self.client.post(url_logout, {"refresh": refresh_token})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Try to use blacklisted refresh token to obtain a new access token
        self.client.credentials()  # clear credentials
        url_refresh = reverse('api_refresh')
        refresh_response = self.client.post(url_refresh, {"refresh": refresh_token})
        self.assertEqual(refresh_response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_role_based_permissions(self):
        # Log in as Employee
        url_login = reverse('api_login')
        login_response = self.client.post(url_login, {
            "email": "employee@company.local",
            "password": "SecurePassword123!"
        })
        access_token = login_response.data["data"]["access"]
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        # Employee should be forbidden from accessing reports
        url_reports = reverse('reports-v1', kwargs={'report_type': 'top-salaries'})
        reports_response = self.client.get(url_reports)
        self.assertEqual(reports_response.status_code, status.HTTP_403_FORBIDDEN)
        
        # Employee should be forbidden from accessing employee list
        url_emp_list = reverse('employee-v1-list')
        emp_list_response = self.client.get(url_emp_list)
        self.assertEqual(emp_list_response.status_code, status.HTTP_403_FORBIDDEN)
        
        # Verify security log was populated for permission denial
        denied_logs = SecurityLog.objects.filter(user=self.employee_user, action="Permission Denied")
        self.assertTrue(denied_logs.exists())

    def test_profile_api_allowed_for_employee(self):
        # Log in as Employee
        url_login = reverse('api_login')
        login_response = self.client.post(url_login, {
            "email": "employee@company.local",
            "password": "SecurePassword123!"
        })
        access_token = login_response.data["data"]["access"]
        
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        # Employee accesses their own profile
        url_profile = reverse('profile-v1')
        profile_response = self.client.get(url_profile)
        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data["data"]["employee_id"], "EMP00002")

    def test_forgot_and_reset_password_flow(self):
        # Request password reset token
        url_forgot = reverse('api_forgot_password')
        forgot_resp = self.client.post(url_forgot, {"email": "employee@company.local"})
        self.assertEqual(forgot_resp.status_code, status.HTTP_200_OK)
        
        # Fetch token from cache
        # The key prefix is: password_reset_token_
        # We can find it because cache keys can be inspected, or we query cache key directly
        # Let's inspect mock cache items
        token = None
        for key in cache._cache.keys():  # type: ignore
            if "password_reset_token_" in key:
                idx = key.find("password_reset_token_")
                full_cache_key = key[idx:]
                token = full_cache_key.replace("password_reset_token_", "")
                break
        
        self.assertIsNotNone(token)
        
        # Reset password with token
        url_reset = reverse('api_reset_password')
        reset_resp = self.client.post(url_reset, {
            "token": token,
            "new_password": "NewSecurePassword456!"
        })
        self.assertEqual(reset_resp.status_code, status.HTTP_200_OK)
        
        # Verify reset token is consumed and user password is changed
        self.assertIsNone(cache.get(f"password_reset_token_{token}"))
        
        # Attempt login with new password
        url_login = reverse('api_login')
        login_resp = self.client.post(url_login, {
            "email": "employee@company.local",
            "password": "NewSecurePassword456!"
        })
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)

    def test_file_upload_validation(self):
        # Create a valid PNG image in memory using PIL
        valid_img_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        img = Image.new("RGB", (100, 100), color="red")
        img.save(valid_img_file, format="PNG")
        valid_img_file.seek(0)
        
        valid_upload = SimpleUploadedFile(
            name="profile.png",
            content=valid_img_file.read(),
            content_type="image/png"
        )
        
        # Create an invalid file (malicious text file renamed to jpg)
        invalid_upload = SimpleUploadedFile(
            name="malicious.jpg",
            content=b"console.log('malicious script executed');",
            content_type="image/jpeg"
        )
        
        # Log in as Employee
        url_login = reverse('api_login')
        login_response = self.client.post(url_login, {
            "email": "employee@company.local",
            "password": "SecurePassword123!"
        })
        access_token = login_response.data["data"]["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        
        url_profile = reverse('profile-v1')
        
        # 1. Test invalid image upload (should be rejected)
        response_invalid = self.client.put(
            url_profile, 
            {"profile_image": invalid_upload}, 
            format="multipart"
        )
        self.assertEqual(response_invalid.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("profile_image", response_invalid.data)
        
        # 2. Test valid image upload (should succeed)
        response_valid = self.client.put(
            url_profile, 
            {"profile_image": valid_upload}, 
            format="multipart"
        )
        self.assertEqual(response_valid.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response_valid.data["data"]["profile_image"])

    def test_django_form_profile_upload_success(self):
        # Create a valid PNG image in memory using PIL
        valid_img_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        img = Image.new("RGB", (100, 100), color="blue")
        img.save(valid_img_file, format="PNG")
        valid_img_file.seek(0)
        
        valid_upload = SimpleUploadedFile(
            name="avatar.png",
            content=valid_img_file.read(),
            content_type="image/png"
        )
        
        # Log in using standard Django test client session
        login_success = self.client.login(email="employee@company.local", password="SecurePassword123!")
        self.assertTrue(login_success)
        
        # Hit the Django profile view with POST data
        url_profile = reverse('accounts:profile')
        response = self.client.post(url_profile, {
            "first_name": "EmployeeNew",
            "last_name": "UserNew",
            "phone": "9876543210",
            "profile_image": valid_upload
        })
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)  # Should redirect on success
        
        # Verify the user profile_image was updated
        self.employee_user.refresh_from_db()
        self.assertTrue(self.employee_user.profile_image.name.startswith("profile_images/avatar"))

    def test_verify_email_flow(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.http import urlsafe_base64_encode
        from django.utils.encoding import force_bytes
        
        # Create an inactive user
        user = User.objects.create_user(
            email="verify_test@company.local",
            password="SecurePassword123!",
            employee_id="EMP99881",
            is_active=False
        )
        
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        url = reverse('accounts:verify_email', kwargs={'uidb64': uid, 'token': token})
        
        # 1. First click: Valid activation
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)  # redirects to dashboard
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        
        # 2. Second click: already verified (redirects to login with info message)
        response_second = self.client.get(url)
        self.assertEqual(response_second.status_code, 302)
        self.assertIn(reverse('accounts:login'), response_second.url)


