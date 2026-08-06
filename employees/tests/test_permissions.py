from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from employees.models import Employee
from departments.models import Department
from employees.permissions import (
    IsAdmin,
    IsHR,
    IsManager,
    IsEmployee,
    EmployeePermission,
)


class EmployeePermissionTest(TestCase):

    def setUp(self):

        self.factory = APIRequestFactory()

        self.department = Department.objects.create(
            name="IT",
            code="IT001"
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Developer",
            salary=50000,
            joining_date="2025-01-01",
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

    def test_is_admin(self):

        user = self.create_user("ADMIN")
        request = self.factory.get("/")
        request.user = user

        self.assertTrue(IsAdmin().has_permission(request, None))

    def test_is_hr(self):

        user = self.create_user("HR")
        request = self.factory.get("/")
        request.user = user

        self.assertTrue(IsHR().has_permission(request, None))

    def test_is_manager(self):

        user = self.create_user("MANAGER")
        request = self.factory.get("/")
        request.user = user

        self.assertTrue(IsManager().has_permission(request, None))

    def test_is_employee_permission(self):

        user = self.create_user("EMPLOYEE")
        user.email = "subhash@gmail.com"

        request = self.factory.get("/")
        request.user = user

        permission = IsEmployee()

        self.assertTrue(permission.has_permission(request, None))
        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.employee
            )
        )

    def test_employee_permission_admin(self):

        user = self.create_user("ADMIN")

        request = self.factory.post("/")
        request.user = user

        permission = EmployeePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_permission_hr(self):

        user = self.create_user("HR")

        request = self.factory.post("/")
        request.user = user

        permission = EmployeePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_permission_manager_read(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = EmployeePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_permission_manager_write(self):

        user = self.create_user("MANAGER")

        request = self.factory.post("/")
        request.user = user

        permission = EmployeePermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_employee_permission_employee_read(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = EmployeePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_permission_employee_write(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.post("/")
        request.user = user

        permission = EmployeePermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_employee_object_permission_admin(self):

        user = self.create_user("ADMIN")

        request = self.factory.get("/")
        request.user = user

        permission = EmployeePermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.employee
            )
        )

    def test_employee_object_permission_employee(self):

        user = self.create_user("EMPLOYEE")
        user.email = self.employee.email

        request = self.factory.get("/")
        request.user = user

        permission = EmployeePermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.employee
            )
        )