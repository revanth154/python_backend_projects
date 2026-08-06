from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from notifications.models import Notification


class NotificationModelTest(TestCase):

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

    def test_create_notification(self):
        notification = Notification.objects.create(
            employee=self.employee,
            notification_type="GENERAL",
            title="Welcome",
            message="Welcome to the company.",
        )

        self.assertEqual(notification.title, "Welcome")
        self.assertFalse(notification.is_read)
        self.assertFalse(notification.email_sent)

    def test_default_ordering_is_most_recent_first(self):
        first = Notification.objects.create(
            employee=self.employee,
            title="First",
            message="First message.",
        )
        second = Notification.objects.create(
            employee=self.employee,
            title="Second",
            message="Second message.",
        )

        notifications = list(Notification.objects.all())

        self.assertEqual(notifications[0], second)
        self.assertEqual(notifications[1], first)
