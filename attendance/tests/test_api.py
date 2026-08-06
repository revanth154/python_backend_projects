from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from attendance.models import Attendance
from departments.models import Department
from employees.models import Employee


class AttendanceAPITest(APITestCase):

    def setUp(self):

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

        self.user = User.objects.create_user(
            employee_id="EMP001",
            email="admin@gmail.com",
            phone="9999999999",
            password="Admin@123",
            first_name="Admin",
            last_name="User",
            role="ADMIN",
        )

        self.client.force_authenticate(
            user=self.user
        )

        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date=timezone.localdate() - timedelta(days=1),
            check_in="09:00:00",
            check_out="18:00:00",
            status="PRESENT",
        )

        self.list_url = reverse(
            "attendance-list"
        )

        self.detail_url = reverse(
            "attendance-detail",
            args=[self.attendance.id],
        )

    # -------------------------------------------------

    def test_get_attendance_list(self):

        response = self.client.get(
            self.list_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_get_attendance_detail(self):

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_create_attendance(self):

        data = {

            "employee": self.employee.id,

            "date": str(timezone.localdate()),

            "check_in": "09:10:00",

            "status": "PRESENT",

        }

        response = self.client.post(
            self.list_url,
            data,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

    # -------------------------------------------------

    def test_update_attendance(self):

        response = self.client.patch(

            self.detail_url,

            {

                "remarks": "Updated",

            },

            format="json",

        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_delete_attendance(self):

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

    # -------------------------------------------------

    def test_statistics_api(self):

        url = reverse(
            "attendance-statistics"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_dashboard_api(self):

        url = reverse(
            "attendance-dashboard"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_monthly_report(self):

        url = reverse(
            "attendance-monthly-report"
        )

        response = self.client.get(

            url,

            {

                "month": timezone.localdate().month,

                "year": timezone.localdate().year,

            },

        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_analytics_api(self):

        url = reverse(
            "attendance-analytics"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # -------------------------------------------------

    def test_unauthenticated_access(self):

        self.client.force_authenticate(
            user=None
        )

        response = self.client.get(
            self.list_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )