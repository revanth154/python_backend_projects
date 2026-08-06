from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import AuditLog
from .utils import log_action

User = get_user_model()


class AuditLogTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username='admin2', email='admin2@example.com', password='Pass1234', role='admin')

    def test_log_action_creates_entry(self):
        log_action(self.admin, 'LOGIN', 'test login')
        self.assertEqual(AuditLog.objects.count(), 1)

    def test_only_admin_can_view_logs(self):
        log_action(self.admin, 'LOGIN', 'test login')
        other = User.objects.create_user(username='emp2', email='emp2@example.com', password='Pass1234', role='employee')
        self.client.force_authenticate(user=other)
        response = self.client.get('/api/v1/audit-logs/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        response = self.client.get('/api/v1/audit-logs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
