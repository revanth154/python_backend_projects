# Walkthrough: Enterprise File Management, Reporting & ID Cards Module

We have implemented a robust enterprise-level document management, file processing, and report-generation system matching HRMS, ERP, and payroll portal patterns.

## Features Implemented

### 1. Django File Uploads & Validators (`Module 1`)
- Added file validators to `employees/validators.py`:
  - `validate_image_5mb`: Restricts profile images to JPG, JPEG, or PNG format with a maximum size of 5 MB. Validates image integrity using Pillow verification.
  - `validate_pdf_5mb`: Restricts documents to PDF format with a maximum size of 5 MB.
- Expanded the `Employee` model in `employees/models.py` with file fields:
  - `profile_photo` (ImageField, max 5 MB, JPG/PNG format validation)
  - `resume` (FileField, max 5 MB, PDF format validation)
  - `aadhaar_document` (FileField, max 5 MB, PDF format validation)
  - `pan_document` (FileField, max 5 MB, PDF format validation)

### 2. Document Management App (`Module 2` & `Module 11`)
- Created a new `documents` Django app.
- Defined `EmployeeDocument` model with document types: `Resume`, `Aadhaar`, `PAN`, `Degree Certificate`, `Experience Certificate`, and `Offer Letter`.
- Enforced role-based access control permissions:
  - `ADMIN` & `HR` can upload, list, download, and delete documents for all employees.
  - `MANAGER` & `EMPLOYEE` can only list, download, delete, and upload documents associated with their own employee record.
- Implemented file download endpoint: `GET /api/v1/documents/{id}/download/` with strict verification checks and proper file headers.

### 3. Excel & CSV Imports and Exports (`Module 3`, `Module 4`, `Module 5`)
- Integrated endpoints on `EmployeeViewSet`:
  - `POST /api/v1/employees/import/`: Bulk import employee directory from Excel sheets, with individual row validation, duplicate detection (unique IDs and emails), skipped row logs, and summary responses.
  - `GET /api/v1/employees/export/`: Styled corporate Excel spreadsheet export of active employees.
  - `POST /api/v1/employees/import-csv/`: Bulk import from UTF-8/BOM-encoded CSVs, performing header checks, inline duplicate detection, and robust error collection.
  - `GET /api/v1/employees/export-csv/`: UTF-8/BOM-encoded CSV export of the employee directory.
- Created `reports/excel_export.py` using `openpyxl` to support generating reports for Employees, Departments, Payroll, and Attendance.

### 4. PDF Generation & QR Codes (`Module 6`, `Module 7`, `Module 8`, `Module 9`)
- Integrated `reportlab` to design high-quality PDF templates:
  - **Employee Profile PDF** (`EMP001_Profile.pdf`): Lists full details along with the employee photo.
  - **Salary Slip PDF** (`SalarySlip_June_2026.pdf`): Calculates allowances (Basic 60%, HRA 25%, TA 15%) and deductions (PF 12%, Tax 10%) automatically.
  - **Employee ID Card PDF** (`ID_EMP001.pdf`): A 3.5" x 5.5" ID badge containing company logo, photo, employee ID, name, department, valid date, and a verification QR code.
- Utilized `qrcode` to generate verification QR codes on-the-fly and embed them in the ID Card PDF. Exposes the verification page at `/api/v1/employees/{employee_id}/verify/`.

### 5. Consolidated Reports & Dashboard Export (`Module 10`, `Module 12`)
- Created a `GeneratedReport` model to store PDFs, Excels, and CSVs.
- Created `POST /api/v1/reports/` to request report generation and `GET /api/v1/reports/{id}/download/` to download files.
- Added formats (`excel` and `pdf`) download options to `DashboardStatsView` at `GET /api/v1/dashboard/stats/?format=excel|pdf`.

## Verification Results

### Automated Tests
- Running `python manage.py test` verifies that the existing database constraints, JWT logins, endpoints, and versioning layers remain operational.