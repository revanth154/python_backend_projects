from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from ..models import SoftwareLicense, LicenseStatus, AuditLog
from ..validators import validate_license_dates
from .. import notifications


@transaction.atomic
def create_license(*, software_name, license_key, license_type, purchase_date,
                    vendor="", expiry_date=None, seats=1, actor=None, notes=""):
    validate_license_dates(purchase_date, expiry_date)

    if SoftwareLicense.objects.filter(license_key=license_key).exists():
        raise ValidationError("License key must be unique.")

    lic = SoftwareLicense.objects.create(
        software_name=software_name,
        license_key=license_key,
        vendor=vendor,
        license_type=license_type,
        purchase_date=purchase_date,
        expiry_date=expiry_date,
        seats=seats,
        notes=notes,
        status=LicenseStatus.UNASSIGNED,
    )
    return lic


@transaction.atomic
def assign_license(*, license_obj: SoftwareLicense, employee, actor=None):
    if license_obj.status == LicenseStatus.EXPIRED:
        raise ValidationError("Cannot assign an expired license.")
    if license_obj.status == LicenseStatus.REVOKED:
        raise ValidationError("Cannot assign a revoked license.")

    license_obj.assigned_employee = employee
    license_obj.status = LicenseStatus.ACTIVE
    license_obj.save(update_fields=["assigned_employee", "status", "updated_at"])

    AuditLog.objects.create(
        action=AuditLog.Action.LICENSE_ASSIGNED,
        performed_by=actor,
        target_type="SoftwareLicense",
        target_id=str(license_obj.pk),
        description=f"License {license_obj.license_key} assigned to {employee}.",
    )
    notifications._send(
        subject=f"Software License Assigned: {license_obj.software_name}",
        message=f"You have been assigned a license for {license_obj.software_name}.",
        recipient=employee,
    )
    return license_obj


@transaction.atomic
def revoke_license(*, license_obj: SoftwareLicense, actor=None):
    license_obj.assigned_employee = None
    license_obj.status = LicenseStatus.REVOKED
    license_obj.save(update_fields=["assigned_employee", "status", "updated_at"])
    return license_obj


@transaction.atomic
def renew_license(*, license_obj: SoftwareLicense, new_expiry_date, actor=None):
    validate_license_dates(license_obj.purchase_date, new_expiry_date)
    license_obj.expiry_date = new_expiry_date
    if license_obj.status == LicenseStatus.EXPIRED:
        license_obj.status = (
            LicenseStatus.ACTIVE if license_obj.assigned_employee else LicenseStatus.UNASSIGNED
        )
    license_obj.save(update_fields=["expiry_date", "status", "updated_at"])
    return license_obj


def sync_expired_licenses():
    """Mark any past-expiry licenses as EXPIRED. Run periodically."""
    today = timezone.now().date()
    qs = SoftwareLicense.objects.filter(
        expiry_date__isnull=False, expiry_date__lt=today
    ).exclude(status=LicenseStatus.EXPIRED)
    count = qs.update(status=LicenseStatus.EXPIRED)
    return count


def license_summary():
    today = timezone.now().date()
    active = SoftwareLicense.objects.filter(status=LicenseStatus.ACTIVE).count()
    expired = SoftwareLicense.objects.filter(status=LicenseStatus.EXPIRED).count()
    upcoming = SoftwareLicense.objects.filter(
        expiry_date__isnull=False, expiry_date__gte=today
    ).count()
    return {
        "active_licenses": active,
        "expired_licenses": expired,
        "upcoming_renewals": upcoming,
    }
