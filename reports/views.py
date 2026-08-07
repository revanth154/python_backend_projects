import os
import datetime
from django.conf import settings
from django.core.files.base import ContentFile
from django.http import FileResponse, Http404
from django.db.models import Count, Avg
from rest_framework import viewsets, permissions, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import GeneratedReport
from .serializers import GeneratedReportSerializer
from employees.models import Employee
from departments.models import Department
from payroll.models import Payroll
from attendance.models import Attendance
from api.responses import SuccessResponse, ErrorResponse

# Import generators
from .excel_export import (
    export_employees_to_excel,
    export_departments_to_excel,
    export_salary_report_to_excel,
    export_attendance_report_to_excel
)
from .csv_handler import export_to_csv
from .pdf_generator import (
    generate_employee_report_pdf,
    generate_department_report_pdf,
    generate_salary_report_pdf,
    generate_attendance_report_pdf
)

class IsAdminOrHR(permissions.BasePermission):
    """
    Allow access only to ADMIN and HR roles.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role in ['ADMIN', 'HR']

class GeneratedReportViewSet(viewsets.ModelViewSet):
    serializer_class = GeneratedReportSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrHR]

    def get_queryset(self):
        return GeneratedReport.objects.all().order_by('-created_at')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report_type = serializer.validated_data['report_type']
        fmt = serializer.validated_data['format']
        
        # Build file name
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"report_{report_type}_{timestamp}.{fmt}"
        temp_dir = os.path.join(settings.MEDIA_ROOT, 'reports')
        os.makedirs(temp_dir, exist_ok=True)
        temp_file_path = os.path.join(temp_dir, filename)

        # 1. Fetch relevant dataset
        if report_type == 'employee':
            dataset = Employee.objects.select_related('department').all()
        elif report_type == 'department':
            dataset = Department.objects.annotate(
                total_employees=Count('employee'),
                average_salary=Avg('employee__salary')
            ).all()
        elif report_type == 'salary':
            dataset = Payroll.objects.select_related('employee').all()
            # Fallback if payroll table is empty: create dummy rows or list employees
            if not dataset.exists():
                dataset = Employee.objects.select_related('department').all()
        elif report_type == 'attendance':
            dataset = Attendance.objects.select_related('employee').all()
        else:
            return Response({"success": False, "message": "Invalid report type"}, status=status.HTTP_400_BAD_REQUEST)

        # 2. Render based on format
        try:
            if fmt == 'pdf':
                if report_type == 'employee':
                    generate_employee_report_pdf(dataset, temp_file_path)
                elif report_type == 'department':
                    generate_department_report_pdf(dataset, temp_file_path)
                elif report_type == 'salary':
                    generate_salary_report_pdf(dataset, temp_file_path)
                elif report_type == 'attendance':
                    generate_attendance_report_pdf(dataset, temp_file_path)
                    
            elif fmt == 'excel':
                if report_type == 'employee':
                    wb = export_employees_to_excel(dataset)
                elif report_type == 'department':
                    wb = export_departments_to_excel(dataset)
                elif report_type == 'salary':
                    wb = export_salary_report_to_excel(dataset)
                elif report_type == 'attendance':
                    wb = export_attendance_report_to_excel(dataset)
                wb.save(temp_file_path)
                
            elif fmt == 'csv':
                # Write CSV to file
                with open(temp_file_path, mode='w', encoding='utf-8-sig', newline='') as f:
                    writer = csv_writer = None
                    if report_type == 'employee':
                        headers = ["Employee ID", "First Name", "Last Name", "Email", "Phone", "Department", "Designation", "Salary", "Joining Date"]
                        writer = csv_writer = csv_write_helper(f, headers)
                        for emp in dataset:
                            writer.writerow([emp.employee_id, emp.first_name, emp.last_name, emp.email, emp.phone, emp.department.name, emp.designation, float(emp.salary), emp.joining_date])
                    elif report_type == 'department':
                        headers = ["Department ID", "Department Name", "Total Employees", "Average Salary (INR)"]
                        writer = csv_writer = csv_write_helper(f, headers)
                        for dept in dataset:
                            writer.writerow([dept.id, dept.name, getattr(dept, 'total_employees', 0), float(getattr(dept, 'average_salary', 0.0))])
                    elif report_type == 'salary':
                        headers = ["Employee ID", "Name", "Month", "Basic", "Allowances", "Deductions", "Net Salary"]
                        writer = csv_writer = csv_write_helper(f, headers)
                        for p in dataset:
                            salary_val = float(p.salary) if hasattr(p, 'salary') else float(p.net_salary)
                            basic = salary_val * 0.6
                            allowances = salary_val * 0.4
                            deductions = basic * 0.22
                            net_salary = salary_val - deductions if hasattr(p, 'salary') else float(p.net_salary)
                            name = f"{p.employee.first_name} {p.employee.last_name}" if hasattr(p, 'employee') else f"{p.first_name} {p.last_name}"
                            emp_id = p.employee.employee_id if hasattr(p, 'employee') else p.employee_id
                            writer.writerow([emp_id, name, getattr(p, 'month', 'June 2026'), basic, allowances, deductions, net_salary])
                    elif report_type == 'attendance':
                        headers = ["Employee ID", "Name", "Date", "Status"]
                        writer = csv_writer = csv_write_helper(f, headers)
                        for att in dataset:
                            writer.writerow([att.employee.employee_id, f"{att.employee.first_name} {att.employee.last_name}", att.date, att.status])

            # Read file to save to model instance
            with open(temp_file_path, 'rb') as f:
                report_instance = GeneratedReport(
                    report_type=report_type,
                    format=fmt,
                    created_by=request.user
                )
                report_instance.file.save(filename, ContentFile(f.read()), save=False)
                report_instance.save()

            # Remove the temporary file if it was created outside media management
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception:
                    pass

            out_serializer = self.get_serializer(report_instance)
            return SuccessResponse(data=out_serializer.data, message="Report generated successfully", status=status.HTTP_201_CREATED)
            
        except Exception as e:
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception:
                    pass
            return Response({"success": False, "message": f"Failed to generate report: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'], url_path='download')
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.file:
            raise Http404("Report has no file associated.")
            
        file_path = report.file.path
        if not os.path.exists(file_path):
            return Response({"success": False, "message": "File does not exist on disk."}, status=status.HTTP_404_NOT_FOUND)
            
        content_types = {
            'pdf': 'application/pdf',
            'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'csv': 'text/csv'
        }
        content_type = content_types.get(report.format, 'application/octet-stream')
        
        try:
            response = FileResponse(open(file_path, 'rb'), content_type=content_type)
            filename = os.path.basename(file_path)
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            return Response({"success": False, "message": f"Error downloading report file: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def csv_write_helper(file_handle, headers):
    import csv
    writer = csv.writer(file_handle)
    writer.writerow(headers)
    return writer
