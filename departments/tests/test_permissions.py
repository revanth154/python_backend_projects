from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from departments.models import Department
from departments.permissions import DepartmentPermission


class DepartmentPermissionTest(TestCase):

    def setUp(self):

        self.factory = APIRequestFactory()

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department"
        )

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

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_hr_has_full_access(self):

        user = self.create_user("HR")

        request = self.factory.post("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_read_only(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_write_denied(self):

        user = self.create_user("MANAGER")

        request = self.factory.post("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_employee_read_only(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_write_denied(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.post("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_anonymous_denied(self):

        request = self.factory.get("/")

        class Anonymous:
            is_authenticated = False

        request.user = Anonymous()

        permission = DepartmentPermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_object_permission_admin(self):

        user = self.create_user("ADMIN")

        request = self.factory.get("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.department
            )
        )

    def test_object_permission_hr(self):

        user = self.create_user("HR")

        request = self.factory.get("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.department
            )
        )

    def test_object_permission_manager(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.department
            )
        )

    def test_object_permission_employee(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = DepartmentPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.department
            )
        )