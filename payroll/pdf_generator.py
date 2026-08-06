import os

from django.conf import settings

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)


class PayslipPDFGenerator:

    @staticmethod
    def generate(payslip):

        folder = os.path.join(
            settings.MEDIA_ROOT,
            "payslips",
        )

        os.makedirs(folder, exist_ok=True)

        filename = (
            f"Payslip_"
            f"{payslip.employee.employee_id}_"
            f"{payslip.payroll_run.payroll_month}_"
            f"{payslip.payroll_run.payroll_year}.pdf"
        )

        file_path = os.path.join(
            folder,
            filename,
        )

        document = SimpleDocTemplate(file_path)

        styles = getSampleStyleSheet()

        story = []

        story.append(
            Paragraph(
                "<b>Enterprise HRMS</b>",
                styles["Title"],
            )
        )

        story.append(Spacer(1, 0.25 * inch))

        story.append(
            Paragraph(
                f"Employee : {payslip.employee.first_name}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"Employee ID : {payslip.employee.employee_id}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"Payroll Month : {payslip.payroll_run.payroll_month}/{payslip.payroll_run.payroll_year}",
                styles["Normal"],
            )
        )

        story.append(Spacer(1, 0.25 * inch))

        story.append(
            Paragraph(
                f"Gross Salary : {payslip.gross_salary}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"Total Deductions : {payslip.total_deductions}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"<b>Net Salary : {payslip.net_salary}</b>",
                styles["Heading2"],
            )
        )

        story.append(Spacer(1, 0.25 * inch))

        story.append(
            Paragraph(
                f"Working Days : {payslip.working_days}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"Present Days : {payslip.present_days}",
                styles["Normal"],
            )
        )

        story.append(
            Paragraph(
                f"Leave Days : {payslip.leave_days}",
                styles["Normal"],
            )
        )

        document.build(story)

        payslip.pdf_path = f"payslips/{filename}"
        payslip.save(update_fields=["pdf_path"])

        return payslip