"""
External-service integration points, kept isolated so tests can mock them
cleanly (Module 7: Mocking External Services).
"""
import io
import logging

from django.core.mail import send_mail

logger = logging.getLogger("hrms")


def send_welcome_email(employee):
    """Send a welcome email to a newly created employee."""
    return send_mail(
        subject="Welcome to the Company",
        message=f"Hi {employee.first_name}, welcome aboard!",
        from_email=None,
        recipient_list=[employee.email],
    )


def generate_pdf(employee):
    """
    Generate a simple PDF payslip/profile for the employee.
    Returns raw PDF bytes.
    """
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(100, 750, f"Employee: {employee.first_name} {employee.last_name}")
    pdf.drawString(100, 735, f"ID: {employee.employee_id}")
    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


def generate_qrcode(employee):
    """
    Generate a QR code encoding the employee_id.
    Returns raw PNG bytes.
    """
    import qrcode

    img = qrcode.make(employee.employee_id)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.getvalue()


def sync_with_payroll(employee):
    """
    Stub for an external payroll API call. Real implementation would use
    `requests` to call a third-party payroll system; mocked in tests.
    """
    import requests

    response = requests.post(
        "https://payroll.example.com/api/sync",
        json={"employee_id": employee.employee_id, "salary": str(employee.salary)},
        timeout=5,
    )
    response.raise_for_status()
    return response.json()
