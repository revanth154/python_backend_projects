import os

from django.conf import settings
from django.http import FileResponse, Http404

from payroll.pdf_generator import PayslipPDFGenerator


class PayrollPDFService:
    """
    Service for generating and downloading payslip PDFs.
    """

    @staticmethod
    def generate_payslip(payslip):
        """
        Generate the PDF if it does not exist
        and return it as a downloadable response.
        """

        # Generate PDF
        PayslipPDFGenerator.generate(payslip)

        # Full path of generated PDF
        pdf_path = os.path.join(
            settings.MEDIA_ROOT,
            payslip.pdf_path.name,
        )

        # Check file exists
        if not os.path.exists(pdf_path):
            raise Http404("Payslip PDF not found.")

        # Return PDF response
        return FileResponse(
            open(pdf_path, "rb"),
            as_attachment=True,
            filename=os.path.basename(pdf_path),
            content_type="application/pdf",
        )