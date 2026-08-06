import csv
from io import BytesIO

from django.http import HttpResponse

from openpyxl import Workbook

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
)

from .models import Attendance


class AttendanceReportGenerator:

    @staticmethod
    def get_queryset(month=None, year=None):

        queryset = Attendance.objects.select_related(
            "employee",
            "employee__department",
        )

        if month:
            queryset = queryset.filter(
                date__month=month,
            )

        if year:
            queryset = queryset.filter(
                date__year=year,
            )

        return queryset.order_by(
            "employee__employee_id",
            "date",
        )

    # =====================================
    # PDF
    # =====================================

    @classmethod
    def export_pdf(
        cls,
        month=None,
        year=None,
    ):

        queryset = cls.get_queryset(
            month,
            year,
        )

        buffer = BytesIO()

        document = SimpleDocTemplate(
            buffer,
            pagesize=A4,
        )

        data = [

            [
                "Employee ID",
                "Employee",
                "Department",
                "Date",
                "Check In",
                "Check Out",
                "Working Hours",
                "Status",
            ]

        ]

        for attendance in queryset:

            data.append(
                [

                    attendance.employee.employee_id,

                    attendance.employee.full_name,

                    attendance.employee.department.name,

                    str(attendance.date),

                    str(attendance.check_in),

                    str(attendance.check_out or "-"),

                    attendance.working_hours,

                    attendance.status,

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

                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),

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

        response[
            "Content-Disposition"
        ] = 'attachment; filename="attendance_report.pdf"'

        return response

    # =====================================
    # EXCEL
    # =====================================

    @classmethod
    def export_excel(
        cls,
        month=None,
        year=None,
    ):

        queryset = cls.get_queryset(
            month,
            year,
        )

        workbook = Workbook()

        sheet = workbook.active

        sheet.title = "Attendance"

        sheet.append(

            [

                "Employee ID",

                "Employee",

                "Department",

                "Date",

                "Check In",

                "Check Out",

                "Working Hours",

                "Overtime",

                "Status",

            ]

        )

        for attendance in queryset:

            sheet.append(

                [

                    attendance.employee.employee_id,

                    attendance.employee.full_name,

                    attendance.employee.department.name,

                    str(attendance.date),

                    str(attendance.check_in),

                    str(attendance.check_out or "-"),

                    float(attendance.working_hours),

                    float(attendance.overtime_hours),

                    attendance.status,

                ]

            )

        response = HttpResponse(

            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        )

        response[
            "Content-Disposition"
        ] = 'attachment; filename="attendance.xlsx"'

        workbook.save(response)

        return response

    # =====================================
    # CSV
    # =====================================

    @classmethod
    def export_csv(
        cls,
        month=None,
        year=None,
    ):

        queryset = cls.get_queryset(
            month,
            year,
        )

        response = HttpResponse(
            content_type="text/csv",
        )

        response[
            "Content-Disposition"
        ] = 'attachment; filename="attendance.csv"'

        writer = csv.writer(response)

        writer.writerow(

            [

                "Employee ID",

                "Employee",

                "Department",

                "Date",

                "Check In",

                "Check Out",

                "Working Hours",

                "Overtime",

                "Status",

            ]

        )

        for attendance in queryset:

            writer.writerow(

                [

                    attendance.employee.employee_id,

                    attendance.employee.full_name,

                    attendance.employee.department.name,

                    attendance.date,

                    attendance.check_in,

                    attendance.check_out,

                    attendance.working_hours,

                    attendance.overtime_hours,

                    attendance.status,

                ]

            )

        return response