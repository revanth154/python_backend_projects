from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from leave_management.permissions import (
    IsEmployee,
    IsManager,
    IsHR,
)


class PermissionTest(TestCase):

    def setUp(self):

        self.factory = APIRequestFactory()

        self.employee = User.objects.create_user(
            employee_id="EMP001",
            email="employee@test.com",
            first_name="Employee",
            last_name="User",
            phone="9999999991",
            password="password123",
            role="EMPLOYEE",
        )

        self.manager = User.objects.create_user(
            employee_id="MGR001",
            email="manager@test.com",
            first_name="Manager",
            last_name="User",
            phone="9999999992",
            password="password123",
            role="MANAGER",
        )

        self.hr = User.objects.create_user(
            employee_id="HR001",
            email="hr@test.com",
            first_name="HR",
            last_name="User",
            phone="9999999993",
            password="password123",
            role="HR",
        )

    def test_employee_permission(self):

        request = self.factory.get("/")
        request.user = self.employee

        permission = IsEmployee()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_permission(self):

        request = self.factory.get("/")
        request.user = self.manager

        permission = IsManager()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_hr_permission(self):

        request = self.factory.get("/")
        request.user = self.hr

        permission = IsHR()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_cannot_access_manager(self):

        request = self.factory.get("/")
        request.user = self.employee

        permission = IsManager()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_employee_cannot_access_hr(self):

        request = self.factory.get("/")
        request.user = self.employee

        permission = IsHR()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_manager_cannot_access_hr(self):

        request = self.factory.get("/")
        request.user = self.manager

        permission = IsHR()

        self.assertFalse(
            permission.has_permission(request, None)
        )