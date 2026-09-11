"""
Module 7 / Practical Task 5: mocking external services -
send_mail(), generate_pdf(), generate_qrcode() and an external
payroll API call. Verifies call counts, arguments, and exception
handling using unittest.mock.
"""
from unittest.mock import MagicMock, patch

from django.test import TestCase

from employees.services import (
    generate_pdf,
    generate_qrcode,
    send_welcome_email,
    sync_with_payroll,
)
from employees.tests.factories import make_employee


class SendWelcomeEmailMockTests(TestCase):
    @patch("employees.services.send_mail")
    def test_send_welcome_email_calls_send_mail_once(self, mock_send_mail):
        emp = make_employee(first_name="Nina", email="nina@example.com")
        send_welcome_email(emp)
        mock_send_mail.assert_called_once()

    @patch("employees.services.send_mail")
    def test_send_welcome_email_passes_correct_recipient(self, mock_send_mail):
        emp = make_employee(first_name="Omar", email="omar@example.com")
        send_welcome_email(emp)
        _, kwargs = mock_send_mail.call_args
        self.assertEqual(kwargs["recipient_list"], ["omar@example.com"])
        self.assertIn("Omar", kwargs["message"])

    @patch("employees.services.send_mail", side_effect=Exception("SMTP down"))
    def test_send_welcome_email_propagates_exception(self, mock_send_mail):
        emp = make_employee()
        with self.assertRaises(Exception):
            send_welcome_email(emp)


class GeneratePDFMockTests(TestCase):
    @patch("reportlab.pdfgen.canvas.Canvas")
    def test_generate_pdf_uses_canvas(self, mock_canvas_cls):
        mock_canvas = MagicMock()
        mock_canvas_cls.return_value = mock_canvas
        emp = make_employee(first_name="Pat", employee_id="PDFEMP1")
        generate_pdf(emp)
        mock_canvas.drawString.assert_any_call(100, 750, "Employee: Pat " + emp.last_name)
        mock_canvas.save.assert_called_once()

    def test_generate_pdf_returns_bytes_without_mocking(self):
        emp = make_employee(first_name="Real", employee_id="PDFEMP2")
        pdf_bytes = generate_pdf(emp)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))


class GenerateQRCodeMockTests(TestCase):
    @patch("qrcode.make")
    def test_generate_qrcode_calls_qrcode_make_with_employee_id(self, mock_make):
        mock_img = MagicMock()
        mock_make.return_value = mock_img
        emp = make_employee(employee_id="QREMP1")
        generate_qrcode(emp)
        mock_make.assert_called_once_with("QREMP1")
        mock_img.save.assert_called_once()

    def test_generate_qrcode_returns_png_bytes_without_mocking(self):
        emp = make_employee(employee_id="QREMP2")
        png_bytes = generate_qrcode(emp)
        self.assertTrue(png_bytes.startswith(b"\x89PNG"))


class PayrollAPIMockTests(TestCase):
    @patch("requests.post")
    def test_sync_with_payroll_calls_external_api(self, mock_post):
        mock_response = MagicMock()
        mock_response.json.return_value = {"status": "synced"}
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        emp = make_employee(employee_id="PAYEMP1", salary=42000)
        result = sync_with_payroll(emp)

        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "https://payroll.example.com/api/sync")
        self.assertEqual(kwargs["json"]["employee_id"], "PAYEMP1")
        self.assertEqual(result, {"status": "synced"})

    @patch("requests.post")
    def test_sync_with_payroll_raises_on_http_error(self, mock_post):
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = Exception("500 Server Error")
        mock_post.return_value = mock_response

        emp = make_employee(employee_id="PAYEMP2")
        with self.assertRaises(Exception):
            sync_with_payroll(emp)
