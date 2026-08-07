import os
import io
import shutil
from unittest.mock import patch
from django.urls import reverse
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from accounts.models import User
from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll
from attendance.models import Attendance

# Import report utilities
from reports import pdf_generator
from reports import qr_generator
from reports import excel_export
from reports import csv_handler

class CoverageBoosterTests(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        # Setup standard relations
        self.dept = Department.objects.create(name="Engineering", description="Eng Dept")
        
        self.admin_user = User.objects.create_user(
            email="admin@company.local", username="admin@company.local",
            employee_id="ADM001", role="ADMIN", password="testpassword123"
        )
        self.admin_emp = Employee.objects.create(
            employee_id="ADM001", first_name="Admin", last_name="User",
            email="admin@company.local", phone="1112223333", salary=900000.00,
            joining_date="2026-01-01", designation="SysAdmin", department=self.dept, status="active"
        )

        self.emp = Employee.objects.create(
            employee_id="EMP8008", first_name="Alice", last_name="Smith",
            email="alice@company.local", phone="9998887777", salary=500000.00,
            joining_date="2026-01-01", designation="Developer", department=self.dept, status="active"
        )

        self.payroll = Payroll.objects.create(employee=self.emp, month="2026-06", net_salary=500000.00)
        self.att = Attendance.objects.create(employee=self.emp, date="2026-07-15", status="present")

        self.temp_dir = os.path.join(settings.MEDIA_ROOT, 'test_reports_out')
        os.makedirs(self.temp_dir, exist_ok=True)

    def tearDown(self):
        self.throttle_patcher.stop()
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    # ================= 1. TEST PDF GENERATOR MODULE FOR REAL =================
    def test_real_pdf_generation(self):
        # Test generate_profile_pdf without photo
        pdf_path = os.path.join(self.temp_dir, "profile_no_photo.pdf")
        pdf_generator.generate_profile_pdf(self.emp, pdf_path)
        self.assertTrue(os.path.exists(pdf_path))

        # Programmatically create a valid 1-pixel PNG image using PIL to pass all validation checks
        from PIL import Image
        import io
        img_io = io.BytesIO()
        im = Image.new('RGB', (1, 1), color='red')
        im.save(img_io, format='PNG')
        png_bytes = img_io.getvalue()
        photo = SimpleUploadedFile("avatar.png", png_bytes, content_type="image/png")
        self.emp.profile_image = photo
        self.emp.save()
        
        pdf_path_photo = os.path.join(self.temp_dir, "profile_with_photo.pdf")
        pdf_generator.generate_profile_pdf(self.emp, pdf_path_photo)
        self.assertTrue(os.path.exists(pdf_path_photo))

        # Test generate reports pdf
        emp_qs = Employee.objects.all()
        dept_qs = Department.objects.all()
        pay_qs = Payroll.objects.all()
        att_qs = Attendance.objects.all()

        pdf_generator.generate_employee_report_pdf(emp_qs, os.path.join(self.temp_dir, "emp.pdf"))
        pdf_generator.generate_department_report_pdf(dept_qs, os.path.join(self.temp_dir, "dept.pdf"))
        pdf_generator.generate_salary_report_pdf(pay_qs, os.path.join(self.temp_dir, "salary.pdf"))
        pdf_generator.generate_attendance_report_pdf(att_qs, os.path.join(self.temp_dir, "att.pdf"))

    # ================= 2. TEST EXCEL EXPORT MODULE FOR REAL =================
    def test_real_excel_generation(self):
        emp_qs = Employee.objects.all()
        dept_qs = Department.objects.all()
        pay_qs = Payroll.objects.all()
        att_qs = Attendance.objects.all()

        wb1 = excel_export.export_employees_to_excel(emp_qs)
        wb2 = excel_export.export_departments_to_excel(dept_qs)
        wb3 = excel_export.export_salary_report_to_excel(pay_qs)
        wb4 = excel_export.export_attendance_report_to_excel(att_qs)
        self.assertIsNotNone(wb1)
        self.assertIsNotNone(wb2)
        self.assertIsNotNone(wb3)
        self.assertIsNotNone(wb4)

        # Test excel imports
        # Create a basic fake excel binary
        fake_excel_bytes = io.BytesIO(b"fake-excel-binary-data")
        result = excel_export.import_employees_excel(fake_excel_bytes)
        self.assertIn("error", result)

    # ================= 3. TEST CSV EXPORT MODULE FOR REAL =================
    def test_real_csv_generation(self):
        emp_qs = Employee.objects.all()
        def extract(e):
            return [e.employee_id, e.first_name]
        response = csv_handler.export_to_csv(emp_qs, ["ID", "Name"], "employees.csv", extract)
        self.assertEqual(response.status_code, 200)

        # Test CSV import errors/headers missing
        fake_csv = io.BytesIO(b"Employee ID,First Name,Last Name,Email,Phone,Department,Designation,Salary,Joining Date\n")
        result = csv_handler.import_employees_csv(fake_csv)
        self.assertEqual(result.get("total_rows", 0), 0)

        # Test duplicate and validation error rows in CSV
        csv_data = (
            "Employee ID,First Name,Last Name,Email,Phone,Department,Designation,Salary,Joining Date\n"
            "EMP8008,Alice,Smith,alice@company.local,9998887777,Engineering,Developer,500000.00,2026-01-01\n" # Duplicate ID and Email
        )
        fake_csv2 = io.BytesIO(csv_data.encode('utf-8'))
        result2 = csv_handler.import_employees_csv(fake_csv2)
        self.assertTrue(len(result2.get("errors", [])) > 0)

    # ================= 4. TEST QR GENERATOR MODULE FOR REAL =================
    def test_real_qr_generation(self):
        qr_bytes = qr_generator.generate_employee_verification_qr(
            "EMP8008", "Alice Smith", "Engineering", "http://company.local/verify/EMP8008"
        )
        self.assertTrue(len(qr_bytes) > 0)

    # ================= 5. EXTRA VIEWSET ACTIONS & ERROR CONDITIONS =================
    def test_extra_api_endpoints(self):
        self.client.force_authenticate(user=self.admin_user)

        # 1. Invalid report type for RawSQLReportsView (fails URL regex matching, returns 404)
        url_report = "/api/v1/reports/invalid-type/"
        response = self.client.get(url_report)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        # 2. Employee Verification Endpoint
        url_verify = reverse('employee-verify', kwargs={'employee_id': 'EMP8008'})
        response = self.client.get(url_verify)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        url_verify_not_found = reverse('employee-verify', kwargs={'employee_id': 'EMP_INVALID'})
        response = self.client.get(url_verify_not_found)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        # 3. Employee Viewset custom profile-pdf (real)
        url_pdf = reverse('employee-v1-profile-pdf', args=[self.emp.id])
        response = self.client.get(url_pdf)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')

        # 4. Change password validation error (incorrect old password)
        url_pw = reverse('api_change_password')
        response = self.client.post(url_pw, {"old_password": "wrongpassword", "new_password": "newpassword123"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("old_password", response.data)
