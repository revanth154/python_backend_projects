from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from payroll.models import Payroll
from employees.models import Employee
from departments.models import Department
from payroll.permissions import PayrollPermission


class PayrollPermissionTest(TestCase):

    def setUp(self):

        self.factory = APIRequestFactory()

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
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
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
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

        permission = PayrollPermission()

        self.assertTrue(permission.has_permission(request, None))

    def test_hr_has_full_access(self):

        user = self.create_user("HR")

        request = self.factory.post("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(permission.has_permission(request, None))

    def test_manager_read_only(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(permission.has_permission(request, None))

    def test_manager_write_denied(self):

        user = self.create_user("MANAGER")

        request = self.factory.post("/")
        request.user = user

        permission = PayrollPermission()

        self.assertFalse(permission.has_permission(request, None))

    def test_employee_read_only(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(permission.has_permission(request, None))

    def test_employee_write_denied(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.post("/")
        request.user = user

        permission = PayrollPermission()

        self.assertFalse(permission.has_permission(request, None))

    def test_anonymous_denied(self):

        request = self.factory.get("/")

        class Anonymous:
            is_authenticated = False

        request.user = Anonymous()

        permission = PayrollPermission()

        self.assertFalse(permission.has_permission(request, None))

    def test_object_permission_admin(self):

        user = self.create_user("ADMIN")

        request = self.factory.get("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.payroll,
            )
        )

    def test_object_permission_hr(self):

        user = self.create_user("HR")

        request = self.factory.get("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.payroll,
            )
        )

    def test_object_permission_manager_read(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.payroll,
            )
        )

    def test_object_permission_manager_write(self):

        user = self.create_user("MANAGER")

        request = self.factory.put("/")
        request.user = user

        permission = PayrollPermission()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                self.payroll,
            )
        )

    def test_object_permission_employee_read(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = PayrollPermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.payroll,
            )
        )

    def test_object_permission_employee_write(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.delete("/")
        request.user = user

        permission = PayrollPermission()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                self.payroll,
            )
        )