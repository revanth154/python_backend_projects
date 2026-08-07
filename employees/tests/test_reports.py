import os
import shutil
from unittest.mock import patch
from django.urls import reverse
from django.conf import settings
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from accounts.models import User
from departments.models import Department
from employees.models import Employee
from reports.models import GeneratedReport
from attendance.models import Attendance
from payroll.models import Payroll

class ReportAPITests(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test execution stability
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        # Create department
        self.dept = Department.objects.create(name="Engineering", description="Eng Dept")

        # Create users
        self.admin_user = User.objects.create_user(
            email="admin@company.local", username="admin@company.local",
            employee_id="ADM001", role="ADMIN", password="testpassword123"
        )
        self.hr_user = User.objects.create_user(
            email="hr@company.local", username="hr@company.local",
            employee_id="HR001", role="HR", password="testpassword123"
        )
        self.emp_user = User.objects.create_user(
            email="emp@company.local", username="emp@company.local",
            employee_id="EMP1001", role="EMPLOYEE", password="testpassword123"
        )

        # Create mock employee, attendance, and payroll records
        self.emp1 = Employee.objects.create(
            employee_id="EMP1001", first_name="Alice", last_name="Smith",
            email="emp@company.local", phone="1234567890", salary=500000.00,
            joining_date="2026-01-01", designation="Developer", department=self.dept, status="active"
        )
        self.att1 = Attendance.objects.create(
            employee=self.emp1, date="2026-07-15", status="present"
        )
        self.pay1 = Payroll.objects.create(
            employee=self.emp1, month="2026-06", net_salary=500000.00
        )

    def tearDown(self):
        self.throttle_patcher.stop()
        # Clean up generated media reports
        media_report_dir = os.path.join(settings.MEDIA_ROOT, 'reports')
        if os.path.exists(media_report_dir):
            shutil.rmtree(media_report_dir, ignore_errors=True)

    def test_all_report_generation_permutations(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('report-v1-list')
        
        report_types = ['employee', 'department', 'salary', 'attendance']
        formats = ['pdf', 'excel', 'csv']
        
        for r_type in report_types:
            for fmt in formats:
                data = {
                    "report_type": r_type,
                    "format": fmt
                }
                response = self.client.post(url, data, format='json')
                self.assertEqual(
                    response.status_code, status.HTTP_201_CREATED,
                    f"Failed to generate report for type '{r_type}' and format '{fmt}'"
                )
                self.assertTrue(response.data['success'])

    def test_standard_employee_cannot_generate_report(self):
        self.client.force_authenticate(user=self.emp_user)
        url = reverse('report-v1-list')
        data = {
            "report_type": "employee",
            "format": "pdf"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_download_report_success(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('report-v1-list')
        data = {
            "report_type": "employee",
            "format": "csv"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report_id = response.data['data']['id']

        download_url = reverse('report-v1-download', args=[report_id])
        download_resp = self.client.get(download_url)
        self.assertEqual(download_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(download_resp['Content-Type'], 'text/csv')

    def test_download_report_permission_denied_for_employee(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('report-v1-list')
        data = {
            "report_type": "employee",
            "format": "pdf"
        }
        response = self.client.post(url, data, format='json')
        report_id = response.data['data']['id']

        self.client.force_authenticate(user=self.emp_user)
        download_url = reverse('report-v1-download', args=[report_id])
        download_resp = self.client.get(download_url)
        self.assertEqual(download_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_raw_sql_reports(self):
        self.client.force_authenticate(user=self.admin_user)
        
        report_types = ['top-salaries', 'department-summary', 'monthly-payroll', 'attendance-summary']
        for r_type in report_types:
            url = reverse('reports-v1', kwargs={'report_type': r_type})
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertTrue(response.data['success'])
