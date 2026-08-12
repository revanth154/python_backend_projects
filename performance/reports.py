"""
performance/reports.py

Report data builders + exporters (PDF / Excel / CSV) for Module 7.
Data-building functions return plain dicts/lists so they're easy to unit
test independently of the export format.
"""
import csv
import io

from django.db.models import Avg, Count

from .models import Goal, PerformanceReview
from .services import calculate_final_rating, determine_performance_grade


# ---------------------------------------------------------------------------
# Data builders
# ---------------------------------------------------------------------------
def build_employee_performance_report(employee, performance_cycle):
    goals = Goal.objects.filter(employee=employee, performance_cycle=performance_cycle)
    review = PerformanceReview.objects.filter(
        employee=employee, performance_cycle=performance_cycle
    ).first()

    return {
        "employee": str(employee),
        "cycle": performance_cycle.cycle_name,
        "goals": [
            {
                "title": g.title,
                "type": g.goal_type,
                "weightage": float(g.weightage),
                "achievement_percentage": float(g.achievement_percentage),
                "status": g.status,
            }
            for g in goals
        ],
        "self_rating": float(review.self_rating) if review and review.self_rating else None,
        "manager_rating": float(review.manager_rating) if review and review.manager_rating else None,
        "final_rating": float(review.final_rating) if review and review.final_rating else None,
        "grade": determine_performance_grade(review.final_rating) if review else "N/A",
        "promotion_recommended": review.promotion_recommended if review else False,
        "increment_percentage": (
            float(review.increment_percentage)
            if review and review.increment_percentage is not None
            else None
        ),
    }


def build_department_performance_report(department, performance_cycle):
    reviews = PerformanceReview.objects.filter(
        employee__department=department,
        performance_cycle=performance_cycle,
        final_rating__isnull=False,
    )
    avg_rating = reviews.aggregate(avg=Avg("final_rating"))["avg"]
    ranked = reviews.order_by("-final_rating")

    return {
        "department": str(department),
        "cycle": performance_cycle.cycle_name,
        "average_rating": float(avg_rating) if avg_rating is not None else None,
        "top_performers": [
            {"employee": str(r.employee), "final_rating": float(r.final_rating)}
            for r in ranked[:5]
        ],
        "low_performers": [
            {"employee": str(r.employee), "final_rating": float(r.final_rating)}
            for r in ranked.reverse()[:5]
        ],
    }


def build_company_analytics(performance_cycle):
    reviews = PerformanceReview.objects.filter(
        performance_cycle=performance_cycle, final_rating__isnull=False
    )

    distribution = {}
    for r in reviews:
        grade = determine_performance_grade(r.final_rating)
        distribution[grade] = distribution.get(grade, 0) + 1

    promotion_count = reviews.filter(promotion_recommended=True).count()
    increment_budget = sum(
        (float(r.increment_percentage) for r in reviews if r.increment_percentage), 0.0
    )

    by_department = (
        reviews.values("employee__department__name")
        .annotate(avg_rating=Avg("final_rating"), count=Count("id"))
        .order_by("-avg_rating")
    )

    return {
        "cycle": performance_cycle.cycle_name,
        "rating_distribution": distribution,
        "promotion_recommendations": promotion_count,
        "increment_budget_percent_total": increment_budget,
        "performance_by_department": list(by_department),
    }


# ---------------------------------------------------------------------------
# Exporters
# ---------------------------------------------------------------------------
def export_as_csv(rows, fieldnames):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def export_as_excel(rows, fieldnames, sheet_title="Report"):
    """Requires openpyxl. Returns raw xlsx bytes."""
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title
    ws.append(fieldnames)
    for row in rows:
        ws.append([row.get(f, "") for f in fieldnames])

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def export_as_pdf(title, rows, fieldnames):
    """Requires reportlab. Returns raw PDF bytes."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [Paragraph(title, styles["Title"])]

    table_data = [fieldnames] + [[row.get(f, "") for f in fieldnames] for row in rows]
    table = Table(table_data)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return buffer.getvalue()
