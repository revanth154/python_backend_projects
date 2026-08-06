from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from documents.permissions import DocumentPermission


class DocumentPermissionTest(TestCase):

    def setUp(self):
        self.factory = APIRequestFactory()

    def create_user(self, role):
        return User.objects.create_user(
            employee_id=f"{role}001",
            email=f"{role.lower()}@example.com",
            phone=f"99999{len(role)}111",
            password="Test@123",
            first_name=role,
            last_name="User",
            role=role,
        )

    def test_admin_has_full_access(self):

        user = self.create_user("ADMIN")

        request = self.factory.post("/")
        request.user = user

        permission = DocumentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_hr_has_full_access(self):

        user = self.create_user("HR")

        request = self.factory.post("/")
        request.user = user

        permission = DocumentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_read_only(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = DocumentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_write_denied(self):

        user = self.create_user("MANAGER")

        request = self.factory.post("/")
        request.user = user

        permission = DocumentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_employee_read_only(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = DocumentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_write_denied(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.post("/")
        request.user = user

        permission = DocumentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_anonymous_denied(self):

        request = self.factory.get("/")

        class Anonymous:
            is_authenticated = False

        request.user = Anonymous()

        permission = DocumentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_unknown_role_denied(self):

        user = self.create_user("UNKNOWN")

        request = self.factory.get("/")
        request.user = user

        permission = DocumentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )