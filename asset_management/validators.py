"""
Standalone validator functions implementing Module 4 business rules.
Kept separate from services.py so they can be reused by serializers,
model.clean(), and the service layer without circular imports.
"""
from django.core.exceptions import ValidationError

from .models import Asset, AssetStatus, TicketStatus, Priority


def validate_unique_asset_code(asset_code, exclude_pk=None):
    qs = Asset.objects.filter(asset_code=asset_code)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise ValidationError(f"Asset code '{asset_code}' already exists.")


def validate_warranty_after_purchase(purchase_date, warranty_expiry_date):
    if warranty_expiry_date and purchase_date and warranty_expiry_date < purchase_date:
        raise ValidationError("Warranty expiry date cannot be before purchase date.")


def validate_license_dates(purchase_date, expiry_date):
    if expiry_date and purchase_date and expiry_date < purchase_date:
        raise ValidationError("License expiry date cannot be before purchase date.")


def validate_asset_assignable(asset: Asset):
    if asset.status == AssetStatus.UNDER_MAINTENANCE:
        raise ValidationError("Assets under maintenance cannot be assigned.")
    if asset.status == AssetStatus.RETIRED:
        raise ValidationError("Retired assets cannot be assigned.")
    if asset.status == AssetStatus.ASSIGNED or asset.current_assignment is not None:
        raise ValidationError("Asset is already assigned to another employee.")
    if asset.status != AssetStatus.AVAILABLE:
        raise ValidationError(f"Asset is not available for assignment (status: {asset.status}).")


def validate_ticket_editable(ticket):
    if ticket.status == TicketStatus.CLOSED:
        raise ValidationError("Closed support tickets cannot be edited.")


def validate_critical_ticket_assignment(priority, assigned_engineer):
    if priority == Priority.CRITICAL and assigned_engineer is None:
        raise ValidationError("Critical tickets require immediate assignment to an engineer.")
