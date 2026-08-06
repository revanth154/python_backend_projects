from io import BytesIO

from reportlab.pdfgen import canvas


class PDFGenerator:

    @staticmethod
    def employee_pdf(employees):

        buffer = BytesIO()

        pdf = canvas.Canvas(buffer)

        pdf.drawString(
            100,
            800,
            "Employee Report"
        )

        y = 770

        for employee in employees:

            pdf.drawString(
                50,
                y,
                f"{employee.employee_id} | {employee.first_name} | {employee.department.name}"
            )

            y -= 20

        pdf.save()

        buffer.seek(0)

        return buffer