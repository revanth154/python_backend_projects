from datetime import timedelta
from decimal import Decimal

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from departments.models import Department
from employees.models import Employee
from leave_management.models import (
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
)


class LeaveViewsTest(APITestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="IT"
        )

        self.employee_user = User.objects.create_user(
            employee_id="EMP001",
            email="employee@test.com",
            first_name="Subhash",
            last_name="Kumar",
            phone="9876543210",
            password="Password@123",
            role="EMPLOYEE",
        )

        self.manager_user = User.objects.create_user(
            employee_id="MGR001",
            email="manager@test.com",
            first_name="Manager",
            last_name="One",
            phone="9876543211",
            password="Password@123",
            role="MANAGER",
        )

        self.hr_user = User.objects.create_user(
            employee_id="HR001",
            email="hr@test.com",
            first_name="HR",
            last_name="Admin",
            phone="9876543212",
            password="Password@123",
            role="HR",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="employee@test.com",
            phone="9999999999",
            dob="2001-01-01",
            gender="MALE",
            department=self.department,
            designation="Software Engineer",
            salary=50000,
            joining_date="2026-01-01",
        )

        self.leave_type = LeaveType.objects.create(
            name="Casual Leave",
            code="CL",
            annual_quota=12,
        )

        LeaveBalance.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            year=timezone.now().year,
            allocated_days=12,
            used_days=Decimal("0.0"),
            remaining_days=Decimal("12.0"),
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_apply_leave(self):

        self.authenticate(self.employee_user)

        response = self.client.post(
            reverse("apply-leave"),
            {
                "leave_type": self.leave_type.id,
                "start_date": timezone.now().date() + timedelta(days=2),
                "end_date": timezone.now().date() + timedelta(days=4),
                "reason": "Family Function",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    def test_my_leaves(self):

        LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date() + timedelta(days=2),
            end_date=timezone.now().date() + timedelta(days=4),
            total_days=3,
            reason="Vacation",
        )

        self.authenticate(self.employee_user)

        response = self.client.get(
            reverse("my-leaves")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_my_balance(self):

        self.authenticate(self.employee_user)

        response = self.client.get(
            reverse("my-balance")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_manager_approve_leave(self):

        leave = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date() + timedelta(days=2),
            end_date=timezone.now().date() + timedelta(days=4),
            total_days=3,
            reason="Vacation",
        )

        self.authenticate(self.manager_user)

        response = self.client.patch(
            reverse(
                "approve-leave",
                kwargs={"pk": leave.id},
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_manager_reject_leave(self):

        leave = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date() + timedelta(days=2),
            end_date=timezone.now().date() + timedelta(days=4),
            total_days=3,
            reason="Vacation",
        )

        self.authenticate(self.manager_user)

        response = self.client.patch(
            reverse(
                "reject-leave",
                kwargs={"pk": leave.id},
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_hr_final_approve(self):

        leave = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type=self.leave_type,
            start_date=timezone.now().date() + timedelta(days=2),
            end_date=timezone.now().date() + timedelta(days=4),
            total_days=3,
            reason="Vacation",
            status=LeaveStatus.PENDING_HR,
        )

        self.authenticate(self.hr_user)

        response = self.client.patch(
            reverse(
                "final-approve-leave",
                kwargs={"pk": leave.id},
            ),
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )