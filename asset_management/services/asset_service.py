"""
Service layer for the asset_management app.

All business logic lives here. Views must call ONLY these functions and
must never touch the ORM directly for write operations, per Module 5.
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from ..models import (
    Asset,
    AssetAssignment,
    AssetStatus,
    MaintenanceRecord,
    SupportTicket,
    TicketStatus,
    Priority,
    AuditLog,
)
from ..validators import (
    validate_unique_asset_code,
    validate_warranty_after_purchase,
    validate_asset_assignable,
    validate_ticket_editable,
    validate_critical_ticket_assignment,
)
from .. import notifications


# ---------------------------------------------------------------------------
# Asset lifecycle
# ---------------------------------------------------------------------------

@transaction.atomic
def create_asset(*, asset_code, name, category, purchase_date, actor=None,
                  warranty_expiry_date=None, serial_number="", vendor="",
                  cost=None, location="", notes=""):
    validate_unique_asset_code(asset_code)
    validate_warranty_after_purchase(purchase_date, warranty_expiry_date)

    asset = Asset.objects.create(
        asset_code=asset_code,
        name=name,
        category=category,
        purchase_date=purchase_date,
        warranty_expiry_date=warranty_expiry_date,
        serial_number=serial_number,
        vendor=vendor,
        cost=cost,
        location=location,
        notes=notes,
        status=AssetStatus.AVAILABLE,
    )

    AuditLog.objects.create(
        action=AuditLog.Action.ASSET_CREATED,
        performed_by=actor,
        target_type="Asset",
        target_id=str(asset.pk),
        description=f"Asset {asset.asset_code} created.",
    )
    return asset


@transaction.atomic
def assign_asset(*, asset: Asset, employee, assigned_by=None, expected_return_date=None):
    # Lock the row to avoid race conditions on concurrent assignment requests
    asset = Asset.objects.select_for_update().get(pk=asset.pk)

    validate_asset_assignable(asset)

    assignment = AssetAssignment.objects.create(
        asset=asset,
        employee=employee,
        assigned_by=assigned_by,
        expected_return_date=expected_return_date,
    )
    asset.status = AssetStatus.ASSIGNED
    asset.save(update_fields=["status", "updated_at"])

    AuditLog.objects.create(
        action=AuditLog.Action.ASSET_ASSIGNED,
        performed_by=assigned_by,
        target_type="Asset",
        target_id=str(asset.pk),
        description=f"Asset {asset.asset_code} assigned to {employee}.",
    )

    notifications.notify_asset_assignment(assignment)
    return assignment


@transaction.atomic
def return_asset(*, asset: Asset, returned_by=None, condition_notes=""):
    asset = Asset.objects.select_for_update().get(pk=asset.pk)

    assignment = asset.assignments.select_for_update().filter(returned_at__isnull=True).first()
    if assignment is None:
        raise ValidationError("This asset has no active assignment to return.")

    assignment.returned_at = timezone.now()
    assignment.return_condition_notes = condition_notes
    assignment.save(update_fields=["returned_at", "return_condition_notes", "updated_at"])

    # Business rule: returned assets automatically become Available
    asset.status = AssetStatus.AVAILABLE
    asset.save(update_fields=["status", "updated_at"])

    AuditLog.objects.create(
        action=AuditLog.Action.ASSET_RETURNED,
        performed_by=returned_by,
        target_type="Asset",
        target_id=str(asset.pk),
        description=f"Asset {asset.asset_code} returned by {assignment.employee}.",
    )

    notifications.notify_asset_return_reminder(assignment, already_returned=True)
    return assignment


@transaction.atomic
def schedule_maintenance(*, asset: Asset, reason, scheduled_date, scheduled_by=None, cost=None):
    asset = Asset.objects.select_for_update().get(pk=asset.pk)

    if asset.current_assignment is not None:
        raise ValidationError("Cannot schedule maintenance on a currently assigned asset.")

    record = MaintenanceRecord.objects.create(
        asset=asset,
        reason=reason,
        scheduled_date=scheduled_date,
        scheduled_by=scheduled_by,
        cost=cost,
    )
    asset.status = AssetStatus.UNDER_MAINTENANCE
    asset.save(update_fields=["status", "updated_at"])

    AuditLog.objects.create(
        action=AuditLog.Action.MAINTENANCE_SCHEDULED,
        performed_by=scheduled_by,
        target_type="Asset",
        target_id=str(asset.pk),
        description=f"Maintenance scheduled for {asset.asset_code} on {scheduled_date}.",
    )
    return record


@transaction.atomic
def complete_maintenance(*, maintenance: MaintenanceRecord, completed_date=None):
    maintenance.is_completed = True
    maintenance.completed_date = completed_date or timezone.now().date()
    maintenance.save(update_fields=["is_completed", "completed_date", "updated_at"])

    asset = maintenance.asset
    asset.status = AssetStatus.AVAILABLE
    asset.save(update_fields=["status", "updated_at"])
    return maintenance


# ---------------------------------------------------------------------------
# Support tickets
# ---------------------------------------------------------------------------

@transaction.atomic
def create_ticket(*, employee, category, subject, description, priority=Priority.MEDIUM,
                   asset=None, assigned_engineer=None):
    # Business rule: critical tickets require immediate assignment
    if priority == Priority.CRITICAL and assigned_engineer is None:
        raise ValidationError("Critical tickets require immediate assignment to an engineer.")

    ticket = SupportTicket.objects.create(
        employee=employee,
        asset=asset,
        category=category,
        priority=priority,
        subject=subject,
        description=description,
        assigned_engineer=assigned_engineer,
        status=TicketStatus.IN_PROGRESS if assigned_engineer else TicketStatus.OPEN,
    )

    AuditLog.objects.create(
        action=AuditLog.Action.TICKET_CREATED,
        performed_by=employee,
        target_type="SupportTicket",
        target_id=str(ticket.pk),
        description=f"Ticket {ticket.ticket_number} created.",
    )

    if assigned_engineer:
        notifications.notify_ticket_assignment(ticket)

    return ticket


@transaction.atomic
def assign_ticket(*, ticket: SupportTicket, engineer, assigned_by=None):
    validate_ticket_editable(ticket)

    ticket.assigned_engineer = engineer
    if ticket.status == TicketStatus.OPEN:
        ticket.status = TicketStatus.IN_PROGRESS
    ticket.save(update_fields=["assigned_engineer", "status", "updated_at"])

    notifications.notify_ticket_assignment(ticket)
    return ticket


@transaction.atomic
def update_ticket(*, ticket: SupportTicket, **fields):
    """Generic field update, blocked for closed tickets."""
    validate_ticket_editable(ticket)

    for key, value in fields.items():
        setattr(ticket, key, value)
    ticket.save()
    return ticket


@transaction.atomic
def resolve_ticket(*, ticket: SupportTicket, resolution_notes, resolved_by=None):
    validate_ticket_editable(ticket)

    ticket.status = TicketStatus.RESOLVED
    ticket.resolution_notes = resolution_notes
    ticket.save(update_fields=["status", "resolution_notes", "updated_at"])

    AuditLog.objects.create(
        action=AuditLog.Action.TICKET_RESOLVED,
        performed_by=resolved_by,
        target_type="SupportTicket",
        target_id=str(ticket.pk),
        description=f"Ticket {ticket.ticket_number} resolved.",
    )

    notifications.notify_ticket_resolution(ticket)
    return ticket


@transaction.atomic
def close_ticket(*, ticket: SupportTicket, closed_by=None, resolution_notes=None):
    if ticket.status == TicketStatus.CLOSED:
        raise ValidationError("Ticket is already closed.")

    if resolution_notes:
        ticket.resolution_notes = resolution_notes
    ticket.status = TicketStatus.CLOSED
    ticket.closed_at = timezone.now()
    ticket.save(update_fields=["status", "resolution_notes", "closed_at", "updated_at"])

    AuditLog.objects.create(
        action=AuditLog.Action.TICKET_CLOSED,
        performed_by=closed_by,
        target_type="SupportTicket",
        target_id=str(ticket.pk),
        description=f"Ticket {ticket.ticket_number} closed.",
    )
    return ticket


# ---------------------------------------------------------------------------
# Reporting helpers used by dashboard / reports
# ---------------------------------------------------------------------------

def asset_summary():
    total = Asset.objects.count()
    assigned = Asset.objects.filter(status=AssetStatus.ASSIGNED).count()
    available = Asset.objects.filter(status=AssetStatus.AVAILABLE).count()
    maintenance = Asset.objects.filter(status=AssetStatus.UNDER_MAINTENANCE).count()
    retired = Asset.objects.filter(status=AssetStatus.RETIRED).count()

    return {
        "total_assets": total,
        "assigned_assets": assigned,
        "available_assets": available,
        "assets_under_maintenance": maintenance,
        "retired_assets": retired,
    }
