from django.core import mail
from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from accounts.models import User
from notifications.models import Notification
from notifications.services import NotificationService


class NotificationServiceTest(TestCase):

    def setUp(self):
        department = Department.objects.create(name="IT", code="IT001")

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="John",
            last_name="Smith",
            email="john@test.com",
            phone="9876543210",
            dob="1998-01-01",
            gender="MALE",
            department=department,
            designation="Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

    def test_notify_creates_in_app_record_and_sends_email(self):
        notification = NotificationService.notify(
            employee=self.employee,
            notification_type="GENERAL",
            title="Test title",
            message="Test message.",
        )

        self.assertTrue(
            Notification.objects.filter(id=notification.id).exists()
        )
        self.assertTrue(notification.email_sent)

        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["john@test.com"])
        self.assertEqual(mail.outbox[0].subject, "Test title")

    def test_notify_links_recipient_when_user_account_exists(self):
        user = User.objects.create_user(
            employee_id="EMP001",
            email="john@test.com",
            first_name="John",
            last_name="Smith",
            phone="9876543210",
            password="password123",
        )

        notification = NotificationService.notify(
            employee=self.employee,
            notification_type="GENERAL",
            title="Test title",
            message="Test message.",
        )

        self.assertEqual(notification.recipient, user)

    def test_notify_without_matching_user_leaves_recipient_null(self):
        notification = NotificationService.notify(
            employee=self.employee,
            notification_type="GENERAL",
            title="Test title",
            message="Test message.",
        )

        self.assertIsNone(notification.recipient)
