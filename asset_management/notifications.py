"""
Notification dispatch layer (Module 9).

In production these would push to email/Slack/SMS via Celery tasks.
Here they're implemented as simple, swappable functions using Django's
email backend so behavior is testable and pluggable.
"""
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("asset_management.notifications")


def _send(subject, message, recipient):
    if not recipient or not getattr(recipient, "email", None):
        logger.info("Notification skipped (no recipient email): %s", subject)
        return
    try:
        send_mail(
            subject,
            message,
            getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@example.com"),
            [recipient.email],
            fail_silently=True,
        )
    except Exception:  # pragma: no cover - defensive, email backend issues
        logger.exception("Failed to send notification: %s", subject)


def notify_asset_assignment(assignment):
    _send(
        subject=f"Asset Assigned: {assignment.asset.asset_code}",
        message=(
            f"Hi {assignment.employee},\n\n"
            f"The asset {assignment.asset.name} ({assignment.asset.asset_code}) "
            f"has been assigned to you as of {assignment.assigned_at}."
        ),
        recipient=assignment.employee,
    )


def notify_asset_return_reminder(assignment, already_returned=False):
    if already_returned:
        subject = f"Asset Returned: {assignment.asset.asset_code}"
        message = f"Asset {assignment.asset.asset_code} has been marked as returned. Thank you."
    else:
        subject = f"Reminder: Return Asset {assignment.asset.asset_code}"
        message = (
            f"This is a reminder to return asset {assignment.asset.asset_code} "
            f"(expected return date: {assignment.expected_return_date})."
        )
    _send(subject=subject, message=message, recipient=assignment.employee)


def notify_ticket_assignment(ticket):
    if ticket.assigned_engineer:
        _send(
            subject=f"Ticket Assigned: {ticket.ticket_number}",
            message=f"You have been assigned ticket {ticket.ticket_number}: {ticket.subject}",
            recipient=ticket.assigned_engineer,
        )


def notify_ticket_resolution(ticket):
    _send(
        subject=f"Ticket Resolved: {ticket.ticket_number}",
        message=(
            f"Your ticket {ticket.ticket_number} ('{ticket.subject}') has been resolved.\n\n"
            f"Resolution notes: {ticket.resolution_notes}"
        ),
        recipient=ticket.employee,
    )


def notify_warranty_expiry(asset):
    _send(
        subject=f"Warranty Expiring Soon: {asset.asset_code}",
        message=(
            f"The warranty for asset {asset.asset_code} ({asset.name}) "
            f"expires on {asset.warranty_expiry_date}."
        ),
        recipient=getattr(asset.current_assignment, "employee", None),
    )


def notify_license_expiry(license_obj):
    _send(
        subject=f"Software License Expiring: {license_obj.software_name}",
        message=(
            f"The license for {license_obj.software_name} expires on "
            f"{license_obj.expiry_date}. Please renew if still required."
        ),
        recipient=license_obj.assigned_employee,
    )
