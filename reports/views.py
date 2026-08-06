from django.http import FileResponse
from django.http import HttpResponse

from rest_framework.views import APIView

from .services import ReportService
from .pdf_generator import PDFGenerator
from .excel_generator import ExcelGenerator
from .csv_generator import CSVGenerator


class EmployeePDFReport(APIView):

    def get(self, request):

        employees = ReportService.employee_report()

        pdf = PDFGenerator.employee_pdf(
            employees
        )

        return FileResponse(
            pdf,
            as_attachment=True,
            filename="employee_report.pdf",
        )


class EmployeeExcelReport(APIView):

    def get(self, request):

        employees = ReportService.employee_report()

        excel = ExcelGenerator.employee_excel(
            employees
        )

        return FileResponse(
            excel,
            as_attachment=True,
            filename="employee_report.xlsx",
        )


class EmployeeCSVReport(APIView):

    def get(self, request):

        employees = ReportService.employee_report()

        csv_data = CSVGenerator.employee_csv(
            employees
        )

        response = HttpResponse(
            csv_data,
            content_type="text/csv",
        )

        response["Content-Disposition"] = (
            'attachment; filename="employee_report.csv"'
        )

        return response