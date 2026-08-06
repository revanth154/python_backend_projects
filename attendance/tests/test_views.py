from datetime import date, time

from django.http import HttpResponse
from django.urls import reverse
from django.utils import timezone
from unittest.mock import patch

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import User
from attendance.models import Attendance
from departments.models import Department
from employees.models import Employee


class AttendanceViewTest(APITestCase):

    def setUp(self):

        self.admin = User.objects.create_user(
            employee_id="ADMIN001",
            email="admin@test.com",
            phone="9999999999",
            password="Test@123",
            first_name="Admin",
            last_name="User",
            role="ADMIN",
        )

        self.client.force_authenticate(
            user=self.admin
        )

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="ADMIN001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob=date(2000, 1, 1),
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date=date(2025, 1, 1),
        )

        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date=date(2026, 7, 20),
            check_in=time(9, 0),
            check_out=time(18, 0),
            status=Attendance.AttendanceStatus.PRESENT,
        )

        self.list_url = reverse(
            "attendance-list"
        )

        self.detail_url = reverse(
            "attendance-detail",
            args=[self.attendance.id],
        )

    # ============================================================
    # CRUD TESTS
    # ============================================================

    def test_list_attendance(self):

        response = self.client.get(
            self.list_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_retrieve_attendance(self):

        response = self.client.get(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_create_attendance(self):

        data = {
            "employee": self.employee.id,
            "date": "2026-07-21",
            "check_in": "09:15:00",
            "check_out": "18:15:00",
            "status": "PRESENT",
        }

        response = self.client.post(
            self.list_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            Attendance.objects.count(),
            2,
        )

    def test_update_attendance(self):

        data = {
            "employee": self.employee.id,
            "date": "2026-07-20",
            "check_in": "09:30:00",
            "check_out": "18:30:00",
            "status": "HALF_DAY",
        }

        response = self.client.put(
            self.detail_url,
            data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.attendance.refresh_from_db()

        self.assertEqual(
            self.attendance.status,
            "HALF_DAY",
        )

    def test_delete_attendance(self):

        response = self.client.delete(
            self.detail_url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertEqual(
            Attendance.objects.count(),
            0,
        )

    # ============================================================
    # STATISTICS
    # ============================================================

    def test_statistics(self):

        url = reverse(
            "attendance-statistics"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_dashboard(self):

        url = reverse(
            "attendance-dashboard"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_analytics(self):

        url = reverse(
            "attendance-analytics"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_performance(self):

        url = reverse(
            "attendance-performance"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
    # ============================================================
    # MONTHLY REPORT
    # ============================================================

    def test_monthly_report(self):

        url = (
            reverse(
                "attendance-monthly-report"
            )
            + "?month=7"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_monthly_report_without_month(self):

        url = reverse(
            "attendance-monthly-report"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_monthly_report_invalid_month(self):

        url = (
            reverse(
                "attendance-monthly-report"
            )
            + "?month=abc"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_monthly_report_invalid_year(self):

        url = (
            reverse(
                "attendance-monthly-report"
            )
            + "?month=7&year=abc"
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ============================================================
    # CHECK IN
    # ============================================================

    def test_check_in(self):

        Attendance.objects.all().delete()

        url = reverse(
            "attendance-check-in"
        )

        response = self.client.post(
            url,
            {
                "remarks": "Reached office",
            },
            format="json",
        )

        print("\nStatus Code:", response.status_code)
        print("Response Data:", response.data)

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            Attendance.objects.count(),
            1,
        )

    def test_duplicate_check_in(self):

        Attendance.objects.all().delete()

        Attendance.objects.create(
            employee=self.employee,
            date=timezone.localdate(),
            check_in=time(9, 0),
            status=Attendance.AttendanceStatus.PRESENT,
        )

        url = reverse(
            "attendance-check-in"
        )

        response = self.client.post(
            url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # ============================================================
    # CHECK OUT
    # ============================================================

    def test_check_out(self):

        Attendance.objects.all().delete()

        Attendance.objects.create(
            employee=self.employee,
            date=timezone.localdate(),
            check_in=time(0, 1),
            status=Attendance.AttendanceStatus.PRESENT,
        )

        url = reverse(
            "attendance-check-out"
        )

        response = self.client.post(
            url,
            {
                "break_hours": 1,
                "remarks": "Completed work",
            },
            format="json",
        )

        print("\nStatus Code:", response.status_code)
        print("Response Data:", response.data)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        attendance = Attendance.objects.get(
            employee=self.employee,
            date=timezone.localdate(),
        )

        self.assertIsNotNone(
            attendance.check_out
        )

    def test_check_out_without_checkin(self):

        Attendance.objects.all().delete()

        url = reverse(
            "attendance-check-out"
        )

        response = self.client.post(
            url,
            {},
            format="json",
        )

        print("\nStatus Code:", response.status_code)
        print("Response Data:", response.data)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_404_NOT_FOUND,
                status.HTTP_400_BAD_REQUEST,
            ],
        )

    # ============================================================
    # MY ATTENDANCE
    # ============================================================

    def test_my_attendance(self):

        url = reverse(
            "attendance-my-attendance"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ============================================================
    # MY SUMMARY
    # ============================================================

    def test_my_summary(self):

        url = reverse(
            "attendance-my-summary"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIsInstance(
            response.data,
            dict,
        )

    # ============================================================
    # EXPORT PDF
    # ============================================================

    @patch(
        "attendance.services.AttendanceReportGenerator.export_pdf"
    )
    def test_export_pdf(
        self,
        mock_pdf,
    ):

        mock_pdf.return_value = HttpResponse(
            content_type="application/pdf"
        )

        url = reverse(
            "attendance-export-pdf"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ============================================================
    # EXPORT EXCEL
    # ============================================================

    @patch(
        "attendance.services.AttendanceReportGenerator.export_excel"
    )
    def test_export_excel(
        self,
        mock_excel,
    ):

        mock_excel.return_value = HttpResponse(
            content_type="application/vnd.ms-excel"
        )

        url = reverse(
            "attendance-export-excel"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    # ============================================================
    # EXPORT CSV
    # ============================================================

    @patch(
        "attendance.services.AttendanceReportGenerator.export_csv"
    )
    def test_export_csv(
        self,
        mock_csv,
    ):

        mock_csv.return_value = HttpResponse(
            content_type="text/csv"
        )

        url = reverse(
            "attendance-export-csv"
        )

        response = self.client.get(
            url
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )