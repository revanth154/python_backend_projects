from rest_framework.test import APITestCase
from rest_framework import status

from accounts.models import User
from departments.models import Department
from employees.models import Employee
from notifications.models import Notification


class NotificationAPITest(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            employee_id="EMP001",
            email="john@test.com",
            first_name="John",
            last_name="Smith",
            phone="9876543210",
            password="password123",
            role="EMPLOYEE",
        )

        self.other_user = User.objects.create_user(
            employee_id="EMP002",
            email="jane@test.com",
            first_name="Jane",
            last_name="Doe",
            phone="9876543211",
            password="password123",
            role="EMPLOYEE",
        )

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

        self.notification = Notification.objects.create(
            recipient=self.user,
            employee=self.employee,
            title="Mine",
            message="This belongs to me.",
        )

        Notification.objects.create(
            recipient=self.other_user,
            employee=self.employee,
            title="Not mine",
            message="This belongs to someone else.",
        )

        self.client.force_authenticate(user=self.user)

    def test_list_only_returns_own_notifications(self):
        response = self.client.get("/api/v1/notifications/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Mine")

    def test_mark_read(self):
        url = f"/api/v1/notifications/{self.notification.id}/mark_read/"

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.notification.refresh_from_db()
        self.assertTrue(self.notification.is_read)

    def test_unread_count(self):
        response = self.client.get("/api/v1/notifications/unread_count/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unread_count"], 1)

    def test_unauthenticated_request_rejected(self):
        self.client.force_authenticate(user=None)

        response = self.client.get("/api/v1/notifications/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
