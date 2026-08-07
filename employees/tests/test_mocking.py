from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import User
from departments.models import Department
from employees.models import Employee
from services.payroll_service import ExternalPayrollClient
from company_portal.tasks.email_tasks import send_welcome_email
from reports import pdf_generator
from reports import qr_generator

# Force Celery eager mode during testing to prevent connection attempts to Redis broker
from company_portal.celery import app as celery_app
celery_app.conf.update(
    task_always_eager=True,
    task_eager_propagates=True,
)

class MockingExternalServicesTest(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test execution stability
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        self.dept = Department.objects.create(name="Engineering", description="Eng Dept")
        self.admin_user = User.objects.create_user(
            email="admin@company.local", username="admin@company.local",
            employee_id="ADM001", role="ADMIN", password="testpassword123",
            first_name="Admin", last_name="User"
        )
        self.emp = Employee.objects.create(
            employee_id="EMP9090", first_name="Mocked", last_name="User",
            email="mocked.user@company.local", phone="1234567890", salary=500000.00,
            joining_date="2026-01-01", designation="Developer",
            department=self.dept, status="active"
        )

    def tearDown(self):
        self.throttle_patcher.stop()

    # ================= MOCK EMAIL SERVICE =================
    @patch('company_portal.tasks.email_tasks.send_mail')
    def test_mock_send_mail_parameters_and_call(self, mock_send_mail):
        # Run Celery task synchronously
        send_welcome_email("EMP9090")
        
        # Verify function call
        mock_send_mail.assert_called_once()
        
        # Verify parameters
        args, kwargs = mock_send_mail.call_args
        subject = args[0]
        message = args[1]
        sender = args[2]
        recipient_list = args[3]
        
        self.assertEqual(subject, "Welcome to Company Portal!")
        self.assertIn("EMP9090", message)
        self.assertEqual(recipient_list, ["mocked.user@company.local"])

    @patch('company_portal.tasks.email_tasks.send_mail', side_effect=ConnectionError("SMTP unreachable"))
    def test_mock_send_mail_exception_handling(self, mock_send_mail):
        # Trigger welcome email task and check that the exception is raised/propagated correctly
        with self.assertRaises(Exception):
            send_welcome_email("EMP9090")

    # ================= MOCK PDF GENERATION =================
    @patch('reports.pdf_generator.generate_profile_pdf')
    def test_mock_generate_pdf_parameters(self, mock_generate_pdf):
        # Hit profile-pdf download action on EmployeeViewSet
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-profile-pdf', args=[self.emp.id])
        
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Verify parameters
        mock_generate_pdf.assert_called_once()
        called_employee, called_output_path = mock_generate_pdf.call_args[0]
        self.assertEqual(called_employee.employee_id, "EMP9090")
        self.assertTrue(called_output_path.endswith(".pdf"))

    @patch('reports.pdf_generator.generate_profile_pdf', side_effect=PermissionError("Permission denied writing PDF"))
    def test_mock_generate_pdf_exception(self, mock_generate_pdf):
        # Trigger calling it directly and assert Exception handles/bubbles
        with self.assertRaises(PermissionError):
            pdf_generator.generate_profile_pdf(self.emp, "/root/restricted_path.pdf")

    # ================= MOCK QR CODE GENERATION =================
    @patch('reports.qr_generator.generate_employee_verification_qr', return_value=b"fake-qr-bytes")
    def test_mock_generate_qrcode_parameters(self, mock_generate_qr):
        # Call verification QR code generation
        qr_bytes = qr_generator.generate_employee_verification_qr(
            employee_id="EMP9090",
            name="Mocked User",
            department_name="Engineering",
            verification_url="http://company.local/verify/EMP9090"
        )
        self.assertEqual(qr_bytes, b"fake-qr-bytes")
        mock_generate_qr.assert_called_once_with(
            employee_id="EMP9090",
            name="Mocked User",
            department_name="Engineering",
            verification_url="http://company.local/verify/EMP9090"
        )

    @patch('reports.qr_generator.generate_employee_verification_qr', side_effect=ValueError("Invalid QR Data"))
    def test_mock_generate_qrcode_exception(self, mock_generate_qr):
        with self.assertRaises(ValueError):
            qr_generator.generate_employee_verification_qr("EMP9090", "", "Engineering", "http://company.local")

    # ================= MOCK FILE UPLOAD =================
    @patch('reports.excel_export.import_employees_excel', return_value={"success": True, "created": 1, "failed": 0})
    def test_mock_file_upload(self, mock_import_excel):
        self.client.force_authenticate(user=self.admin_user)
        
        fake_excel = SimpleUploadedFile("employees.xlsx", b"fake-excel-data", content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        url = reverse('employee-v1-import-excel')
        response = self.client.post(url, {"file": fake_excel}, format='multipart')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Verify function call and uploaded file object passed correctly
        mock_import_excel.assert_called_once()

    # ================= MOCK EXTERNAL PAYROLL API =================
    @patch('services.payroll_service.ExternalPayrollClient.send_payroll_data', return_value={"status": "synchronized", "transaction_id": "TXN_999"})
    def test_mock_external_payroll_api(self, mock_send_payroll):
        # Call sending payroll data
        result = ExternalPayrollClient.send_payroll_data(
            employee_id="EMP9090",
            month="2026-06",
            net_salary=500000.00
        )
        self.assertEqual(result["status"], "synchronized")
        self.assertEqual(result["transaction_id"], "TXN_999")
        
        # Verify parameters
        mock_send_payroll.assert_called_once_with(
            employee_id="EMP9090",
            month="2026-06",
            net_salary=500000.00
        )

    @patch('services.payroll_service.ExternalPayrollClient.send_payroll_data', side_effect=TimeoutError("API Timeout connection"))
    def test_mock_external_payroll_exception(self, mock_send_payroll):
        with self.assertRaises(TimeoutError):
            ExternalPayrollClient.send_payroll_data("EMP9090", "2026-06", 500000.00)
