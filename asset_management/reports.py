"""
Reporting & analytics (Module 7) and dashboard aggregation (Module 8).

Export formats: JSON (default REST response), CSV, Excel (xlsx via openpyxl),
and PDF (via reportlab). Heavy libs are imported lazily so the app doesn't
hard-fail if they're not installed and JSON-only usage is desired.
"""
import csv
import io
from datetime import timedelta

from django.http import HttpResponse
from django.utils import timezone
from rest_framework.response import Response

from .models import (
    Asset, AssetStatus, SupportTicket, TicketStatus, Priority,
    SoftwareLicense, LicenseStatus,
)


# ---------------------------------------------------------------------------
# Raw data builders
# ---------------------------------------------------------------------------

def asset_report_data():
    return {
        "total_assets": Asset.objects.count(),
        "assigned_assets": Asset.objects.filter(status=AssetStatus.ASSIGNED).count(),
        "available_assets": Asset.objects.filter(status=AssetStatus.AVAILABLE).count(),
        "assets_under_maintenance": Asset.objects.filter(
            status=AssetStatus.UNDER_MAINTENANCE
        ).count(),
    }


def support_report_data():
    open_tickets = SupportTicket.objects.filter(status=TicketStatus.OPEN).count()
    resolved_tickets = SupportTicket.objects.filter(status=TicketStatus.RESOLVED).count()

    closed_qs = SupportTicket.objects.filter(closed_at__isnull=False)
    total_seconds = 0
    count = 0
    for t in closed_qs.only("created_at", "closed_at"):
        total_seconds += (t.closed_at - t.created_at).total_seconds()
        count += 1
    avg_resolution_hours = round((total_seconds / count) / 3600, 2) if count else 0

    by_priority = {
        choice.value: SupportTicket.objects.filter(priority=choice.value).count()
        for choice in Priority
    }

    return {
        "open_tickets": open_tickets,
        "resolved_tickets": resolved_tickets,
        "average_resolution_time_hours": avg_resolution_hours,
        "tickets_by_priority": by_priority,
    }


def license_report_data():
    today = timezone.now().date()
    horizon = today + timedelta(days=30)
    return {
        "active_licenses": SoftwareLicense.objects.filter(status=LicenseStatus.ACTIVE).count(),
        "expired_licenses": SoftwareLicense.objects.filter(status=LicenseStatus.EXPIRED).count(),
        "upcoming_renewals": SoftwareLicense.objects.filter(
            expiry_date__isnull=False, expiry_date__gte=today, expiry_date__lte=horizon
        ).count(),
    }


def dashboard_summary():
    from .models import AssetCategory
    assets_by_category = {
        choice.value: Asset.objects.filter(category=choice.value).count()
        for choice in AssetCategory
    }

    today = timezone.now().date()
    horizon = today + timedelta(days=30)

    return {
        "total_assets": Asset.objects.count(),
        "available_assets": Asset.objects.filter(status=AssetStatus.AVAILABLE).count(),
        "assigned_assets": Asset.objects.filter(status=AssetStatus.ASSIGNED).count(),
        "maintenance_requests": Asset.objects.filter(
            status=AssetStatus.UNDER_MAINTENANCE
        ).count(),
        "open_support_tickets": SupportTicket.objects.filter(status=TicketStatus.OPEN).count(),
        "expiring_software_licenses": SoftwareLicense.objects.filter(
            expiry_date__isnull=False, expiry_date__gte=today, expiry_date__lte=horizon
        ).count(),
        "assets_by_category": assets_by_category,
    }


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------

def _dict_to_csv_response(data: dict, filename: str):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    writer = csv.writer(response)
    writer.writerow(["Metric", "Value"])
    for key, value in data.items():
        if isinstance(value, dict):
            for sub_key, sub_value in value.items():
                writer.writerow([f"{key}.{sub_key}", sub_value])
        else:
            writer.writerow([key, value])
    return response


def _dict_to_excel_response(data: dict, filename: str):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append(["Metric", "Value"])
    for key, value in data.items():
        if isinstance(value, dict):
            for sub_key, sub_value in value.items():
                ws.append([f"{key}.{sub_key}", sub_value])
        else:
            ws.append([key, value])

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = HttpResponse(
        buffer.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return response


def _dict_to_pdf_response(data: dict, title: str, filename: str):
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    y = height - 50
    p.setFont("Helvetica-Bold", 16)
    p.drawString(50, y, title)
    y -= 30
    p.setFont("Helvetica", 11)

    for key, value in data.items():
        if isinstance(value, dict):
            p.drawString(50, y, f"{key}:")
            y -= 18
            for sub_key, sub_value in value.items():
                p.drawString(70, y, f"- {sub_key}: {sub_value}")
                y -= 16
        else:
            p.drawString(50, y, f"{key}: {value}")
            y -= 18
        if y < 60:
            p.showPage()
            y = height - 50

    p.save()
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
    return response


def _export(data: dict, fmt: str, title: str, filename: str):
    fmt = (fmt or "json").lower()
    if fmt == "csv":
        return _dict_to_csv_response(data, filename)
    if fmt in ("xlsx", "excel"):
        return _dict_to_excel_response(data, filename)
    if fmt == "pdf":
        return _dict_to_pdf_response(data, title, filename)
    return Response(data)


def export_asset_report(fmt="json"):
    return _export(asset_report_data(), fmt, "Asset Report", "asset_report")


def export_support_report(fmt="json"):
    return _export(support_report_data(), fmt, "IT Support Report", "support_report")


def export_license_report(fmt="json"):
    return _export(license_report_data(), fmt, "Software License Report", "license_report")
