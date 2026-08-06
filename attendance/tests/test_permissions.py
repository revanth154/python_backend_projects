from django.test import TestCase
from rest_framework.test import APIRequestFactory

from accounts.models import User
from attendance.models import Attendance
from attendance.permissions import AttendancePermission
from departments.models import Department
from employees.models import Employee


class AttendancePermissionTest(TestCase):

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

        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date="2026-07-23",
            check_in="09:00:00",
            check_out="18:00:00",
            status="PRESENT",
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

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_hr_has_full_access(self):

        user = self.create_user("HR")

        request = self.factory.post("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_read_only(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_manager_write_denied(self):

        user = self.create_user("MANAGER")

        request = self.factory.post("/")
        request.user = user

        permission = AttendancePermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_employee_read_only(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_permission(request, None)
        )

    def test_employee_write_denied(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.put("/")
        request.user = user

        permission = AttendancePermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_anonymous_denied(self):

        request = self.factory.get("/")

        class Anonymous:
            is_authenticated = False

        request.user = Anonymous()

        permission = AttendancePermission()

        self.assertFalse(
            permission.has_permission(request, None)
        )

    def test_object_permission_admin(self):

        user = self.create_user("ADMIN")

        request = self.factory.get("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.attendance,
            )
        )

    def test_object_permission_hr(self):

        user = self.create_user("HR")

        request = self.factory.get("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.attendance,
            )
        )

    def test_object_permission_manager_read(self):

        user = self.create_user("MANAGER")

        request = self.factory.get("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.attendance,
            )
        )

    def test_object_permission_manager_write(self):

        user = self.create_user("MANAGER")

        request = self.factory.delete("/")
        request.user = user

        permission = AttendancePermission()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                self.attendance,
            )
        )

    def test_object_permission_employee_read(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.get("/")
        request.user = user

        permission = AttendancePermission()

        self.assertTrue(
            permission.has_object_permission(
                request,
                None,
                self.attendance,
            )
        )

    def test_object_permission_employee_write(self):

        user = self.create_user("EMPLOYEE")

        request = self.factory.patch("/")
        request.user = user

        permission = AttendancePermission()

        self.assertFalse(
            permission.has_object_permission(
                request,
                None,
                self.attendance,
            )
        )