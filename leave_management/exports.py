import csv
from io import BytesIO

from django.http import HttpResponse

from openpyxl import Workbook

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
)


class LeaveExportService:
    """
    Export Leave Reports.
    """

    @staticmethod
    def export_leave_pdf(queryset):
        """
        Export Leave Report as PDF.
        """

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=letter,
        )

        data = [
            [
                "Employee",
                "Leave Type",
                "Start Date",
                "End Date",
                "Days",
                "Status",
            ]
        ]

        for leave in queryset:
            data.append(
                [
                    str(leave.employee),
                    leave.leave_type.name,
                    str(leave.start_date),
                    str(leave.end_date),
                    leave.total_days,
                    leave.status,
                ]
            )

        table = Table(data)

        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                ]
            )
        )

        document.build([table])

        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(
            pdf,
            content_type="application/pdf",
        )

        response["Content-Disposition"] = (
            'attachment; filename="leave_report.pdf"'
        )

        return response

    @staticmethod
    def export_leave_excel(queryset):
        """
        Export Leave Report as Excel.
        """

        workbook = Workbook()

        worksheet = workbook.active
        worksheet.title = "Leave Report"

        worksheet.append(
            [
                "Employee",
                "Leave Type",
                "Start Date",
                "End Date",
                "Days",
                "Status",
            ]
        )

        for leave in queryset:
            worksheet.append(
                [
                    str(leave.employee),
                    leave.leave_type.name,
                    str(leave.start_date),
                    str(leave.end_date),
                    float(leave.total_days),
                    leave.status,
                ]
            )

        response = HttpResponse(
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = (
            'attachment; filename="leave_report.xlsx"'
        )

        workbook.save(response)

        return response

    @staticmethod
    def export_leave_csv(queryset):
        """
        Export Leave Report as CSV.
        """

        response = HttpResponse(
            content_type="text/csv"
        )

        response["Content-Disposition"] = (
            'attachment; filename="leave_report.csv"'
        )

        writer = csv.writer(response)

        writer.writerow(
            [
                "Employee",
                "Leave Type",
                "Start Date",
                "End Date",
                "Days",
                "Status",
            ]
        )

        for leave in queryset:
            writer.writerow(
                [
                    str(leave.employee),
                    leave.leave_type.name,
                    leave.start_date,
                    leave.end_date,
                    leave.total_days,
                    leave.status,
                ]
            )

        return response