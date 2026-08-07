import csv
import io
import datetime
from django.http import HttpResponse
from django.db import transaction
from django.utils.dateparse import parse_date
from employees.models import Employee
from departments.models import Department

def export_to_csv(queryset, headers, filename, data_extractor_func):
    """
    Builds a UTF-8 CSV response for exporting queries.
    """
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Write UTF-8 BOM for Excel compatibility
    response.write(u'\ufeff'.encode('utf-8'))
    
    writer = csv.writer(response)
    writer.writerow(headers)
    
    for obj in queryset:
        row_data = data_extractor_func(obj)
        writer.writerow(row_data)
        
    return response


def import_employees_csv(file_obj):
    """
    Processes employee data uploaded via CSV.
    Validates headers and checks for duplicates.
    """
    csv_data = file_obj.read().decode('utf-8-sig') # Decodes UTF-8 with BOM
    reader = csv.reader(io.StringIO(csv_data))
    
    try:
        headers = next(reader)
    except StopIteration:
        return {"error": "CSV file is empty."}
        
    expected_headers = [
        "Employee ID", "First Name", "Last Name", "Email", "Phone", 
        "Department", "Designation", "Salary", "Joining Date"
    ]
    
    # Check headers (case-insensitive strip validation)
    stripped_headers = [h.strip().lower() for h in headers]
    stripped_expected = [h.lower() for h in expected_headers]
    
    for h in stripped_expected:
        if h not in stripped_headers:
            return {"error": f"Header '{h}' is missing. Expected headers: {', '.join(expected_headers)}"}
            
    header_indices = {h: stripped_headers.index(h.lower()) for h in expected_headers}

    total_rows = 0
    created = 0
    failed = 0
    errors = []

    seen_ids = set()
    seen_emails = set()

    for row_idx, row in enumerate(reader, 2):
        if not row or not any(row):
            continue
            
        total_rows += 1
        row_errors = {}
        
        try:
            emp_id = row[header_indices["Employee ID"]].strip()
            first_name = row[header_indices["First Name"]].strip()
            last_name = row[header_indices["Last Name"]].strip()
            email = row[header_indices["Email"]].strip()
            phone = row[header_indices["Phone"]].strip()
            dept_name = row[header_indices["Department"]].strip()
            designation = row[header_indices["Designation"]].strip()
            salary_str = row[header_indices["Salary"]].strip()
            joining_date_str = row[header_indices["Joining Date"]].strip()
        except IndexError:
            failed += 1
            errors.append({"row": row_idx, "errors": {"format": "Row has missing columns."}})
            continue

        # Employee ID duplicate checks
        if not emp_id:
            row_errors['employee_id'] = "Employee ID is required."
        elif emp_id in seen_ids:
            row_errors['employee_id'] = f"Duplicate Employee ID '{emp_id}' in CSV."
        elif Employee.objects.filter(employee_id=emp_id).exists():
            row_errors['employee_id'] = f"Employee ID '{emp_id}' already exists in database."
        else:
            seen_ids.add(emp_id)

        # Email duplicate checks
        if not email:
            row_errors['email'] = "Email is required."
        elif email in seen_emails:
            row_errors['email'] = f"Duplicate Email '{email}' in CSV."
        elif Employee.objects.filter(email=email).exists():
            row_errors['email'] = f"Email '{email}' already exists in database."
        else:
            seen_emails.add(email)

        if not first_name:
            row_errors['first_name'] = "First Name is required."
        if not last_name:
            row_errors['last_name'] = "Last Name is required."

        # Department lookup
        dept = None
        if not dept_name:
            row_errors['department'] = "Department Name is required."
        else:
            dept = Department.objects.filter(name__iexact=dept_name).first()
            if not dept:
                row_errors['department'] = f"Department '{dept_name}' does not exist."

        # Salary check
        salary_val = 0.0
        try:
            salary_val = float(salary_str)
            if salary_val < 10000:
                row_errors['salary'] = "Salary must be at least 10000."
        except ValueError:
            row_errors['salary'] = "Invalid decimal number for salary."

        # Joining Date checks
        parsed_date = parse_date(joining_date_str)
        if not parsed_date:
            row_errors['joining_date'] = "Invalid date format. Use YYYY-MM-DD."
        elif parsed_date > datetime.date.today():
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
