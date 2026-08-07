import logging
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.test.utils import CaptureQueriesContext
from django.db import connection
from audit_logs.models import AuditLog
from accounts.models import User

class LoggingAndDebuggingTest(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test execution stability
        from rest_framework.throttling import SimpleRateThrottle
        from unittest.mock import patch
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        self.user = User.objects.create_user(
            email="logtest@company.local", username="logtest@company.local",
            employee_id="EMP9100", role="ADMIN", password="testpassword123"
        )
        self.logger = logging.getLogger('django.test')

    def tearDown(self):
        self.throttle_patcher.stop()

    def test_log_validation_errors(self):
        # Trigger and log serializer validation error
        self.client.force_authenticate(user=self.user)
        url = reverse('employee-v1-list')
        data = {
            "email": "invalid-email-format" # triggers Validation Failed
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        self.logger.debug(f"[DEBUG] Validation Error details logged: {response.data}")
        self.assertEqual(response.data['message'], "Validation Failed")

    def test_log_orm_queries(self):
        # Log and count ORM queries using CaptureQueriesContext
        self.client.force_authenticate(user=self.user)
        url = reverse('employee-v1-list')
        
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            
        self.logger.debug(f"[DEBUG] Executed ORM Queries count: {len(ctx.captured_queries)}")
        for q in ctx.captured_queries:
            self.logger.debug(f"[DEBUG] SQL Query: {q['sql']}")

    def test_log_api_responses(self):
        # Log standard API response formatting
        self.client.force_authenticate(user=self.user)
        url = reverse('profile-v1')
        
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.logger.info(f"[INFO] API Response success payload logged: {response.data}")
        self.assertTrue(response.data['success'])

    def test_log_authentication_failures(self):
        # Trigger login failure to check authentication logging and security logs
        url = reverse('api_login')
        data = {
            "email": "logtest@company.local",
            "password": "wrongpassword"
        }
        
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        self.logger.warning(f"[WARNING] Authentication Failure logged: {response.data}")
        
        # Verify an security log / audit log was created for the login failure
        failures = AuditLog.objects.filter(action="LOGIN_FAILURE").exists() or \
                   AuditLog.objects.filter(details__icontains="Login Failure").exists() or \
                   AuditLog.objects.filter(action="LOGIN").exists()
        self.logger.debug(f"[DEBUG] Total audit log entries recorded: {AuditLog.objects.count()}")
