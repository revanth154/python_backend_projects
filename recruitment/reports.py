import csv
from io import BytesIO

from django.http import HttpResponse
from django.db.models import Avg, Count

from openpyxl import Workbook

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from .models import (
    JobPosition,
    Candidate,
    Interview,
    Offer,
)


class RecruitmentReportService:

    @staticmethod
    def job_report():

        return {
            "total_jobs": JobPosition.objects.count(),
            "open_positions": JobPosition.objects.filter(
                status="OPEN"
            ).count(),
            "closed_positions": JobPosition.objects.filter(
                status="CLOSED"
            ).count(),
            "vacancy_count": sum(
                JobPosition.objects.values_list(
                    "vacancies",
                    flat=True
                )
            ),
        }

    @staticmethod
    def candidate_report():

        return {
            "applied": Candidate.objects.filter(
                status="APPLIED"
            ).count(),

            "interviewed": Candidate.objects.filter(
                status="INTERVIEWED"
            ).count(),

            "selected": Candidate.objects.filter(
                status="SELECTED"
            ).count(),

            "rejected": Candidate.objects.filter(
                status="REJECTED"
            ).count(),

            "joined": Candidate.objects.filter(
                status="JOINED"
            ).count(),
        }

    @staticmethod
    def interview_analytics():

        total = Interview.objects.count()

        completed = Interview.objects.filter(
            status="COMPLETED"
        ).count()

        average_rating = Interview.objects.aggregate(
            Avg("rating")
        )["rating__avg"]

        success_rate = 0

        if total > 0:
            success_rate = (completed / total) * 100

        return {
            "total_interviews": total,
            "completed": completed,
            "average_rating": average_rating,
            "success_rate": round(success_rate, 2),
        }

    @staticmethod
    def export_csv():

        response = HttpResponse(
            content_type="text/csv"
        )

        response[
            "Content-Disposition"
        ] = 'attachment; filename="recruitment_report.csv"'

        writer = csv.writer(response)

        writer.writerow([
            "Candidate",
            "Email",
            "Status",
            "Experience",
        ])

        for candidate in Candidate.objects.all():

            writer.writerow([
                f"{candidate.first_name} {candidate.last_name}",
                candidate.email,
                candidate.status,
                candidate.experience,
            ])

        return response

    @staticmethod
    def export_excel():

        workbook = Workbook()

        sheet = workbook.active

        sheet.title = "Recruitment Report"

        sheet.append([
            "Candidate",
            "Email",
            "Status",
            "Experience",
        ])

        for candidate in Candidate.objects.all():

            sheet.append([
                f"{candidate.first_name} {candidate.last_name}",
                candidate.email,
                candidate.status,
                float(candidate.experience),
            ])

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        response[
            "Content-Disposition"
        ] = 'attachment; filename="recruitment_report.xlsx"'

        workbook.save(response)

        return response

    @staticmethod
    def export_pdf():

        buffer = BytesIO()

        pdf = canvas.Canvas(
            buffer,
            pagesize=letter,
        )

        pdf.setFont(
            "Helvetica-Bold",
            16,
        )

        pdf.drawString(
            150,
            760,
            "Recruitment Report",
        )

        y = 720

        pdf.setFont(
            "Helvetica",
            11,
        )

        for candidate in Candidate.objects.all():

            pdf.drawString(
                40,
                y,
                f"{candidate.first_name} {candidate.last_name}",
            )

            pdf.drawString(
                220,
                y,
                candidate.status,
            )

            pdf.drawString(
                340,
                y,
                candidate.email,
            )

            y -= 20

            if y < 50:
                pdf.showPage()
                y = 760

        pdf.save()

        buffer.seek(0)

        response = HttpResponse(
            buffer,
            content_type="application/pdf",
        )

        response[
            "Content-Disposition"
        ] = 'attachment; filename="recruitment_report.pdf"'

        return response