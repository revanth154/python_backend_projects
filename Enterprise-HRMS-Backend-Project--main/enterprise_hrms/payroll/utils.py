import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet


def generate_salary_slip_pdf(payroll):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Enterprise HRMS - Salary Slip", styles['Title']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Employee: {payroll.employee.full_name} ({payroll.employee.employee_id})", styles['Normal']))
    elements.append(Paragraph(f"Department: {payroll.employee.department.name if payroll.employee.department else '-'}", styles['Normal']))
    elements.append(Paragraph(f"Pay Period: {payroll.month}/{payroll.year}", styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [
        ['Component', 'Amount'],
        ['Basic Salary', f"{payroll.basic_salary}"],
        ['Allowances', f"{payroll.allowances}"],
        ['Deductions', f"-{payroll.deductions}"],
        ['Net Salary', f"{payroll.net_salary}"],
    ]
    table = Table(data, colWidths=[250, 150])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)
    return buffer
