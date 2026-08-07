import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

def build_excel_response(title, headers, dataset, data_row_extractor):
    """
    Utility helper to build a styled openpyxl Workbook response.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title

    # Styles
    title_font = Font(name='Segoe UI', size=16, bold=True, color='FFFFFF')
    header_font = Font(name='Segoe UI', size=11, bold=True, color='FFFFFF')
    data_font = Font(name='Segoe UI', size=10)
    
    title_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
    header_fill = PatternFill(start_color='2C3E50', end_color='2C3E50', fill_type='solid')
    
    # 1. Title Row
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    title_cell = ws.cell(row=1, column=1, value=title)
    title_cell.font = title_font
    title_cell.fill = title_fill
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 45

    # 2. Header Row
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col_idx, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[2].height = 28

    # 3. Data Rows
    for row_idx, obj in enumerate(dataset, 3):
        row_values = data_row_extractor(obj)
        for col_idx, val in enumerate(row_values, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = data_font
            # Align center for IDs/dates/codes, left for text
            if col_idx in [1, len(headers)] or isinstance(val, (int, float)):
                cell.alignment = Alignment(horizontal='center', vertical='center')
            else:
                cell.alignment = Alignment(horizontal='left', vertical='center')
        ws.row_dimensions[row_idx].height = 22

    # 4. Auto-fit columns
    for col in ws.columns:
        max_len = 0
        for cell in col:
            val_str = str(cell.value or '')
            if len(val_str) > max_len:
                max_len = len(val_str)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 13)

    return wb


def export_employees_to_excel(employees_qs):
    headers = [
        "Employee ID", "First Name", "Last Name", "Email", "Phone", 
        "Department", "Designation", "Salary", "Joining Date", "Status"
    ]
    def extract(emp):
        return [
            emp.employee_id,
            emp.first_name,
            emp.last_name,
            emp.email,
            emp.phone,
            emp.department.name,
            emp.designation,
            float(emp.salary),
            emp.joining_date.strftime('%Y-%m-%d') if emp.joining_date else '',
            emp.get_status_display()
        ]
    return build_excel_response("Employee Records Directory", headers, employees_qs, extract)


def export_departments_to_excel(departments_data):
    """
    departments_data expects a list/queryset with keys/attributes:
    id, name, total_employees, average_salary
    """
    headers = ["Department ID", "Department Name", "Total Employees", "Average Salary (INR)"]
    def extract(dept):
        if isinstance(dept, dict):
            return [
                dept.get('id', ''),
                dept.get('name', ''),
                dept.get('total_employees', 0),
                float(dept.get('average_salary', 0.0))
            ]
        return [
            dept.id,
            dept.name,
            getattr(dept, 'total_employees', 0),
            float(getattr(dept, 'average_salary', 0.0))
        ]
    return build_excel_response("Department Analysis Summary", headers, departments_data, extract)


def export_salary_report_to_excel(payrolls_data):
    """
    payrolls_data expects a list of payroll objects/dictionaries
    """
    headers = ["Payroll ID", "Employee ID", "Employee Name", "Month", "Basic Salary", "Allowances", "Deductions", "Net Salary"]
    def extract(p):
        if isinstance(p, dict):
            return [
                p.get('id', ''),
                p.get('employee__employee_id', ''),
                f"{p.get('employee__first_name', '')} {p.get('employee__last_name', '')}",
                p.get('month', ''),
                float(p.get('basic_salary', 0.0)),
                float(p.get('allowances', 0.0)),
                float(p.get('deductions', 0.0)),
                float(p.get('net_salary', 0.0))
            ]
        salary_val = float(p.salary) if hasattr(p, 'salary') else float(p.net_salary)
        basic = salary_val * 0.6
        allowances = salary_val * 0.4
        deductions = basic * 0.22
        net_salary = salary_val - deductions if hasattr(p, 'salary') else float(p.net_salary)
        
        return [
            p.id,
            p.employee.employee_id,
            f"{p.employee.first_name} {p.employee.last_name}",
            getattr(p, 'month', 'June 2026'),
            basic,
            allowances,
            deductions,
            net_salary
        ]
    return build_excel_response("Monthly Payroll Ledger", headers, payrolls_data, extract)


def export_attendance_report_to_excel(attendance_qs):
    headers = ["Employee ID", "Employee Name", "Date", "Status"]
    def extract(att):
        return [
            att.employee.employee_id,
            f"{att.employee.first_name} {att.employee.last_name}",
            att.date.strftime('%Y-%m-%d') if att.date else '',
            att.get_status_display() if hasattr(att, 'get_status_display') else att.status
        ]
    return build_excel_response("Employee Attendance Logs", headers, attendance_qs, extract)


def import_employees_excel(file_obj):
    """
    Imports employees from uploaded Excel file.
    Validates fields, skips invalid rows, and registers results.
    """
    import datetime
    from django.db import transaction
    from django.utils.dateparse import parse_date
    from employees.models import Employee
    from departments.models import Department

    try:
        wb = openpyxl.load_workbook(file_obj)
    except Exception as e:
        return {"error": f"Invalid Excel file: {str(e)}"}
    ws = wb.active
    
    total_rows = 0
    created = 0
    failed = 0
    errors = []

    seen_ids = set()
    seen_emails = set()

    # Iterate starting from row 2
    for row_idx in range(2, ws.max_row + 1):
        row_values = [ws.cell(row=row_idx, column=col_idx).value for col_idx in range(1, 10)]
        if not any(v is not None for v in row_values):
            continue
            
        total_rows += 1
        emp_id, first_name, last_name, email, phone, dept_name, designation, salary, joining_date = row_values
        row_errors = {}

        # Strip/sanitize strings
        emp_id = str(emp_id).strip() if emp_id is not None else ""
        first_name = str(first_name).strip() if first_name is not None else ""
        last_name = str(last_name).strip() if last_name is not None else ""
        email = str(email).strip() if email is not None else ""
        phone = str(phone).strip() if phone is not None else ""
        dept_name = str(dept_name).strip() if dept_name is not None else ""
        designation = str(designation).strip() if designation is not None else ""

        # Validate unique Employee ID
        if not emp_id:
            row_errors['employee_id'] = "Employee ID is required."
        elif emp_id in seen_ids:
            row_errors['employee_id'] = f"Duplicate Employee ID '{emp_id}' in Excel sheet."
        elif Employee.objects.filter(employee_id=emp_id).exists():
            row_errors['employee_id'] = f"Employee ID '{emp_id}' already exists."
        else:
            seen_ids.add(emp_id)

        # Validate unique Email
        if not email:
            row_errors['email'] = "Email is required."
        elif email in seen_emails:
            row_errors['email'] = f"Duplicate Email '{email}' in Excel sheet."
        elif Employee.objects.filter(email=email).exists():
            row_errors['email'] = f"Email '{email}' already exists."
        else:
            seen_emails.add(email)

        if not first_name:
            row_errors['first_name'] = "First Name is required."
        if not last_name:
            row_errors['last_name'] = "Last Name is required."

        # Department lookup
        dept = None
        if not dept_name:
            row_errors['department'] = "Department is required."
        else:
            dept = Department.objects.filter(name__iexact=dept_name).first()
            if not dept:
                row_errors['department'] = f"Department '{dept_name}' does not exist."

        # Salary check
        salary_val = 0.0
        try:
            if salary is None:
                row_errors['salary'] = "Salary is required."
            else:
                salary_val = float(salary)
                if salary_val < 400000:
                    row_errors['salary'] = "Salary must be at least INR 400,000."
        except ValueError:
            row_errors['salary'] = "Invalid salary amount."

        # Joining Date checks
        parsed_date = None
        if not joining_date:
            row_errors['joining_date'] = "Joining date is required."
        else:
            if isinstance(joining_date, datetime.date):
                parsed_date = joining_date
            elif isinstance(joining_date, datetime.datetime):
                parsed_date = joining_date.date()
            else:
                parsed_date = parse_date(str(joining_date).strip())
                if not parsed_date:
                    row_errors['joining_date'] = "Invalid date format. Use YYYY-MM-DD."
            
            if parsed_date and parsed_date > datetime.date.today():
                row_errors['joining_date'] = "Joining date cannot be in the future."

        if row_errors:
            failed += 1
            errors.append({"row": row_idx, "errors": row_errors})
        else:
            try:
                with transaction.atomic():
                    Employee.objects.create(
                        employee_id=emp_id,
                        first_name=first_name,
                        last_name=last_name,
                        email=email,
                        phone=phone,
                        department=dept,
                        designation=designation,
                        salary=salary_val,
                        joining_date=parsed_date,
                        status='active'
                    )
                created += 1
            except Exception as e:
                failed += 1
                errors.append({"row": row_idx, "errors": {"system": str(e)}})

    return {
        "total_rows": total_rows,
        "created": created,
        "failed": failed,
        "errors": errors
    }

