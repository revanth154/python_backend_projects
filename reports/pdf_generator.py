import os
import datetime
import io
from django.conf import settings
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

def generate_profile_pdf(employee, output_path):
    """
    Generates a professional corporate profile PDF.
    """
    doc = SimpleDocTemplate(
        output_path, 
        pagesize=letter,
        rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
    )
    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'ProfileTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#1F4E78'),
        spaceAfter=15
    )
    
    header_style = ParagraphStyle(
        'SecHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#2C3E50'),
        spaceBefore=12,
        spaceAfter=8,
        borderPadding=2
    )

    label_style = ParagraphStyle('FieldLabel', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, textColor=colors.HexColor('#2C3E50'))
    value_style = ParagraphStyle('FieldValue', parent=styles['Normal'], fontName='Helvetica', fontSize=10, textColor=colors.HexColor('#2C3E50'))

    # Title
    story.append(Paragraph("EMPLOYEE DOSSIER", title_style))
    story.append(Spacer(1, 10))

    # Details table
    details = [
        [Paragraph("Employee ID", label_style), Paragraph(employee.employee_id, value_style)],
        [Paragraph("Full Name", label_style), Paragraph(f"{employee.first_name} {employee.last_name}", value_style)],
        [Paragraph("Email Address", label_style), Paragraph(employee.email, value_style)],
        [Paragraph("Phone Number", label_style), Paragraph(employee.phone or "N/A", value_style)],
        [Paragraph("Department", label_style), Paragraph(employee.department.name, value_style)],
        [Paragraph("Designation", label_style), Paragraph(employee.designation, value_style)],
        [Paragraph("Current Status", label_style), Paragraph(employee.get_status_display(), value_style)],
        [Paragraph("Salary (Annual)", label_style), Paragraph(f"INR {employee.salary:,.2f}", value_style)],
        [Paragraph("Date of Joining", label_style), Paragraph(employee.joining_date.strftime('%B %d, %Y') if employee.joining_date else "N/A", value_style)],
    ]
    
    table_details = Table(details, colWidths=[2.0*inch, 3.2*inch])
    table_details.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('LINEBELOW', (0,0), (-1,-1), 0.5, colors.HexColor('#ECF0F1')),
    ]))

    # Retrieve profile photo/image
    photo_file = employee.profile_photo or employee.profile_image
    photo_path = photo_file.path if (photo_file and os.path.exists(photo_file.path)) else None

    if photo_path:
        try:
            img = Image(photo_path, width=1.5*inch, height=1.7*inch)
            img.hAlign = 'CENTER'
            
            # Layout: Photo on left, Details on right
            layout_table = Table([[img, table_details]], colWidths=[1.8*inch, 5.2*inch])
            layout_table.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('LEFTPADDING', (1,0), (1,0), 15),
                ('RIGHTPADDING', (0,0), (-1,-1), 0),
                ('BOTTOMPADDING', (0,0), (-1,-1), 0),
                ('TOPPADDING', (0,0), (-1,-1), 0),
            ]))
            story.append(layout_table)
        except Exception:
            story.append(table_details)
    else:
        story.append(table_details)

    doc.build(story)


def generate_salary_slip_pdf(employee, month_year, output_path):
    """
    Generates a payslip with automated basic, allowance, deduction, and net pay calculations.
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=45, leftMargin=45, topMargin=45, bottomMargin=45
    )
    story = []
    styles = getSampleStyleSheet()

    total_sal = float(employee.salary)
    basic = total_sal * 0.60
    hra = total_sal * 0.25
    ta = total_sal * 0.15
    pf = basic * 0.12
    tax = basic * 0.10
    deductions = pf + tax
    net_salary = total_sal - deductions

    title_style = ParagraphStyle(
        'SlipTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=18,
        textColor=colors.HexColor('#1F4E78'),
        alignment=1, # Center
        spaceAfter=5
    )
    sub_title = ParagraphStyle(
        'SlipSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        textColor=colors.HexColor('#7F8C8D'),
        alignment=1,
        spaceAfter=25
    )
    
    label_style = ParagraphStyle('LabelBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, textColor=colors.HexColor('#2C3E50'))
    value_style = ParagraphStyle('ValueNormal', parent=styles['Normal'], fontName='Helvetica', fontSize=9, textColor=colors.HexColor('#2C3E50'))

    story.append(Paragraph("ENTERPRISE CORPORATION", title_style))
    story.append(Paragraph(f"Salary Slip for the Month of {month_year}", sub_title))

    # Basic Employee Details section
    info_data = [
        [Paragraph("Employee ID:", label_style), Paragraph(employee.employee_id, value_style),
         Paragraph("Employee Name:", label_style), Paragraph(f"{employee.first_name} {employee.last_name}", value_style)],
        [Paragraph("Department:", label_style), Paragraph(employee.department.name, value_style),
         Paragraph("Designation:", label_style), Paragraph(employee.designation, value_style)]
    ]
    info_table = Table(info_data, colWidths=[1.3*inch, 2.2*inch, 1.3*inch, 2.2*inch])
    info_table.setStyle(TableStyle([
        ('LINEBELOW', (0,-1), (-1,-1), 1, colors.HexColor('#BDC3C7')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))

    # Breakdown Table
    breakdown_data = [
        [Paragraph("<b>Earnings / Allowances</b>", label_style), Paragraph("<b>Amount (INR)</b>", label_style),
         Paragraph("<b>Deductions</b>", label_style), Paragraph("<b>Amount (INR)</b>", label_style)],
        [Paragraph("Basic Salary (60%)", value_style), Paragraph(f"{basic:,.2f}", value_style),
         Paragraph("Provident Fund (12%)", value_style), Paragraph(f"{pf:,.2f}", value_style)],
        [Paragraph("House Rent Allowance (HRA)", value_style), Paragraph(f"{hra:,.2f}", value_style),
         Paragraph("Income Tax (10%)", value_style), Paragraph(f"{tax:,.2f}", value_style)],
        [Paragraph("Travel Allowance (TA)", value_style), Paragraph(f"{ta:,.2f}", value_style),
         Paragraph("", value_style), Paragraph("", value_style)],
        [Paragraph("<b>Total Earnings</b>", label_style), Paragraph(f"{total_sal:,.2f}", label_style),
         Paragraph("<b>Total Deductions</b>", label_style), Paragraph(f"{deductions:,.2f}", label_style)],
        [Paragraph("<b>Net Salary Payable</b>", label_style), Paragraph(f"<b>{net_salary:,.2f}</b>", label_style),
         Paragraph("", value_style), Paragraph("", value_style)]
    ]
    
    breakdown_table = Table(breakdown_data, colWidths=[2.2*inch, 1.3*inch, 2.2*inch, 1.3*inch])
    breakdown_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#ECF0F1')),
        ('ALIGN', (1,0), (1,-1), 'RIGHT'),
        ('ALIGN', (3,0), (3,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-2), 0.5, colors.HexColor('#BDC3C7')),
        ('LINEBELOW', (0,-2), (-1,-2), 1.5, colors.HexColor('#1F4E78')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(breakdown_table)
    
    doc.build(story)


def generate_id_card_pdf(employee, qr_bytes, output_path):
    """
    Generates a beautifully layout-designed employee ID Card.
    Dimensions: 3.5 inches x 5.5 inches.
    """
    card_width = 3.5 * inch
    card_height = 5.5 * inch
    
    c = canvas.Canvas(output_path, pagesize=(card_width, card_height))
    
    # Outer Border
    c.setStrokeColor(colors.HexColor('#1F4E78'))
    c.setLineWidth(1.5)
    c.setFillColor(colors.white)
    c.rect(4, 4, card_width - 8, card_height - 8, fill=True, stroke=True)
    
    # Header Banner Block
    c.setFillColor(colors.HexColor('#1F4E78'))
    c.rect(4, card_height - 70, card_width - 8, 66, fill=True, stroke=False)
    
    # Header Text
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(card_width / 2.0, card_height - 35, "ENTERPRISE CORP")
    c.setFont("Helvetica", 8)
    c.drawCentredString(card_width / 2.0, card_height - 52, "IDENTIFICATION CARD")
    
    # Photo display
    photo_file = employee.profile_photo or employee.profile_image
    photo_path = photo_file.path if (photo_file and os.path.exists(photo_file.path)) else None
    
    photo_w = 1.15 * inch
    photo_h = 1.35 * inch
    photo_x = (card_width - photo_w) / 2.0
    photo_y = card_height - 185
    
    if photo_path:
        try:
            c.drawImage(photo_path, photo_x, photo_y, width=photo_w, height=photo_h)
        except Exception:
            photo_path = None
            
    if not photo_path:
        c.setFillColor(colors.HexColor('#ECF0F1'))
        c.setStrokeColor(colors.HexColor('#BDC3C7'))
        c.setLineWidth(0.5)
        c.rect(photo_x, photo_y, photo_w, photo_h, fill=True, stroke=True)
        c.setFillColor(colors.HexColor('#7F8C8D'))
        c.setFont("Helvetica", 9)
        c.drawCentredString(card_width / 2.0, photo_y + (photo_h/2.0) - 3, "No Photo")

    # Name and Role
    c.setFillColor(colors.HexColor('#2C3E50'))
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(card_width / 2.0, photo_y - 20, f"{employee.first_name} {employee.last_name}")
    
    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.HexColor('#7F8C8D'))
    c.drawCentredString(card_width / 2.0, photo_y - 34, employee.designation)
    
    # Divider Line
    c.setStrokeColor(colors.HexColor('#ECF0F1'))
    c.setLineWidth(1)
    c.line(15, photo_y - 42, card_width - 15, photo_y - 42)
    
    # Details layout
    text_y = photo_y - 58
    c.setFillColor(colors.HexColor('#2C3E50'))
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(18, text_y, "EMPLOYEE ID:")
    c.setFont("Helvetica", 7.5)
    c.drawString(95, text_y, employee.employee_id)

    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(18, text_y - 13, "DEPARTMENT:")
    c.setFont("Helvetica", 7.5)
    c.drawString(95, text_y - 13, employee.department.name)

    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(18, text_y - 26, "VALID UNTIL:")
    c.setFont("Helvetica", 7.5)
    
    valid_thru = (employee.joining_date + datetime.timedelta(days=365*5)).strftime('%d-%m-%Y') if employee.joining_date else 'Permanent'
    c.drawString(95, text_y - 26, valid_thru)

    # Embed QR Code
    qr_w = 0.95 * inch
    qr_h = 0.95 * inch
    qr_x = (card_width - qr_w) / 2.0
    qr_y = 12
    
    qr_img = ImageReader(io.BytesIO(qr_bytes))
    c.drawImage(qr_img, qr_x, qr_y, width=qr_w, height=qr_h)
    
    c.showPage()
    c.save()


# ================= SYSTEM REPORTS =================

def build_report_pdf(title, headers, dataset, row_extractor, output_path):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36
    )
    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'RepTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#1F4E78'),
        spaceAfter=15
    )
    cell_style = ParagraphStyle('RepCell', parent=styles['Normal'], fontSize=8.5)
    header_cell_style = ParagraphStyle('RepHeaderCell', parent=styles['Normal'], fontSize=9, fontName='Helvetica-Bold', textColor=colors.white)

    story.append(Paragraph(title, title_style))
    story.append(Spacer(1, 10))

    # Generate tables
    table_data = []
    # Header
    table_data.append([Paragraph(h, header_cell_style) for h in headers])
    
    # Body
    for obj in dataset:
        row_values = row_extractor(obj)
        table_data.append([Paragraph(str(val), cell_style) for val in row_values])
        
    rep_table = Table(table_data)
    rep_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2C3E50')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(rep_table)
    
    doc.build(story)


def generate_employee_report_pdf(employees_qs, output_path):
    headers = ["Employee ID", "Full Name", "Email", "Department", "Designation", "Salary", "Status"]
    def extract(emp):
        return [
            emp.employee_id,
            f"{emp.first_name} {emp.last_name}",
            emp.email,
            emp.department.name,
            emp.designation,
            f"INR {emp.salary:,.2f}",
            emp.get_status_display()
        ]
    build_report_pdf("HR Employee Directory Report", headers, employees_qs, extract, output_path)


def generate_department_report_pdf(departments_data, output_path):
    headers = ["Department ID", "Department Name", "Total Employees", "Average Salary (INR)"]
    def extract(dept):
        if isinstance(dept, dict):
            return [
                dept.get('id', ''),
                dept.get('name', ''),
                dept.get('total_employees', 0),
                f"INR {float(dept.get('average_salary', 0.0)):,.2f}"
            ]
        return [
            dept.id,
            dept.name,
            getattr(dept, 'total_employees', 0),
            f"INR {float(getattr(dept, 'average_salary', 0.0)):,.2f}"
        ]
    build_report_pdf("Department Breakdown & Salary Metrics", headers, departments_data, extract, output_path)


def generate_salary_report_pdf(payrolls_data, output_path):
    headers = ["Employee ID", "Name", "Month", "Basic", "Allowances", "Deductions", "Net Salary"]
    def extract(p):
        if isinstance(p, dict):
            return [
                p.get('employee__employee_id', ''),
                f"{p.get('employee__first_name', '')} {p.get('employee__last_name', '')}",
                p.get('month', ''),
                f"INR {float(p.get('basic_salary', 0.0)):,.2f}",
                f"INR {float(p.get('allowances', 0.0)):,.2f}",
                f"INR {float(p.get('deductions', 0.0)):,.2f}",
                f"INR {float(p.get('net_salary', 0.0)):,.2f}"
            ]
        salary_val = float(p.salary) if hasattr(p, 'salary') else float(p.net_salary)
        basic = salary_val * 0.6
        allowances = salary_val * 0.4
        deductions = basic * 0.22
        net_salary = salary_val - deductions if hasattr(p, 'salary') else float(p.net_salary)
        return [
            p.employee.employee_id,
            f"{p.employee.first_name} {p.employee.last_name}",
            getattr(p, 'month', 'June 2026'),
            f"INR {basic:,.2f}",
            f"INR {allowances:,.2f}",
            f"INR {deductions:,.2f}",
            f"INR {net_salary:,.2f}"
        ]
    build_report_pdf("Payroll Remuneration Summary", headers, payrolls_data, extract, output_path)


def generate_attendance_report_pdf(attendance_qs, output_path):
    headers = ["Employee ID", "Employee Name", "Date", "Status"]
    def extract(att):
        return [
            att.employee.employee_id,
            f"{att.employee.first_name} {att.employee.last_name}",
            att.date.strftime('%Y-%m-%d') if att.date else '',
            att.get_status_display() if hasattr(att, 'get_status_display') else att.status
        ]
    build_report_pdf("Employee Attendance Audit Logs", headers, attendance_qs, extract, output_path)
