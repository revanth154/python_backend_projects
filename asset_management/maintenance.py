"""
Maintenance-related helper utilities: warranty checks, upcoming maintenance
lookups, and expiry scans used by scheduled jobs / management commands.
"""
from datetime import timedelta

from django.utils import timezone

from .models import Asset, MaintenanceRecord, SoftwareLicense
from . import notifications


def assets_with_expiring_warranty(days=30):
    today = timezone.now().date()
    horizon = today + timedelta(days=days)
    return Asset.objects.filter(
        warranty_expiry_date__isnull=False,
        warranty_expiry_date__gte=today,
        warranty_expiry_date__lte=horizon,
    )


def licenses_with_expiring_renewal(days=30):
    today = timezone.now().date()
    horizon = today + timedelta(days=days)
    return SoftwareLicense.objects.filter(
        expiry_date__isnull=False,
        expiry_date__gte=today,
        expiry_date__lte=horizon,
    )


def pending_maintenance():
    return MaintenanceRecord.objects.filter(is_completed=False).order_by("scheduled_date")


def run_warranty_expiry_alerts(days=30):
    """Intended to be invoked by a periodic task (e.g. Celery beat / cron)."""
    count = 0
    for asset in assets_with_expiring_warranty(days=days):
        notifications.notify_warranty_expiry(asset)
        count += 1
    return count


def run_license_expiry_alerts(days=30):
    count = 0
    for lic in licenses_with_expiring_renewal(days=days):
        notifications.notify_license_expiry(lic)
        count += 1
    return count
