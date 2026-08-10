import uuid
from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

class AssetCategory(models.TextChoices):
    LAPTOP = "LAPTOP", "Laptop"
    DESKTOP = "DESKTOP", "Desktop"
    MOBILE = "MOBILE", "Mobile"
    MONITOR = "MONITOR", "Monitor"
    PRINTER = "PRINTER", "Printer"
    NETWORK = "NETWORK", "Network Equipment"
    FURNITURE = "FURNITURE", "Furniture"
    SOFTWARE_DEVICE = "SOFTWARE_DEVICE", "Software Device"
    OTHER = "OTHER", "Other"


class AssetStatus(models.TextChoices):
    AVAILABLE = "AVAILABLE", "Available"
    ASSIGNED = "ASSIGNED", "Assigned"
    UNDER_MAINTENANCE = "UNDER_MAINTENANCE", "Under Maintenance"
    RETIRED = "RETIRED", "Retired"
    LOST = "LOST", "Lost"


class Priority(models.TextChoices):
    LOW = "LOW", "Low"
    MEDIUM = "MEDIUM", "Medium"
    HIGH = "HIGH", "High"
    CRITICAL = "CRITICAL", "Critical"


class TicketStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    IN_PROGRESS = "IN_PROGRESS", "In Progress"
    ON_HOLD = "ON_HOLD", "On Hold"
    RESOLVED = "RESOLVED", "Resolved"
    CLOSED = "CLOSED", "Closed"


class TicketCategory(models.TextChoices):
    HARDWARE = "HARDWARE", "Hardware"
    SOFTWARE = "SOFTWARE", "Software"
    NETWORK = "NETWORK", "Network"
    ACCESS = "ACCESS", "Access / Permissions"
    OTHER = "OTHER", "Other"


class LicenseType(models.TextChoices):
    PERPETUAL = "PERPETUAL", "Perpetual"
    SUBSCRIPTION = "SUBSCRIPTION", "Subscription"
    TRIAL = "TRIAL", "Trial"
    OPEN_SOURCE = "OPEN_SOURCE", "Open Source"


class LicenseStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    EXPIRED = "EXPIRED", "Expired"
    REVOKED = "REVOKED", "Revoked"
    UNASSIGNED = "UNASSIGNED", "Unassigned"


# ---------------------------------------------------------------------------
# Core models
# ---------------------------------------------------------------------------

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Asset(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset_code = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=AssetCategory.choices)
    serial_number = models.CharField(max_length=100, blank=True, null=True)
    purchase_date = models.DateField()
    warranty_expiry_date = models.DateField(blank=True, null=True)
    vendor = models.CharField(max_length=200, blank=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    status = models.CharField(
        max_length=30, choices=AssetStatus.choices, default=AssetStatus.AVAILABLE
    )
    location = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.asset_code} - {self.name}"

    def clean(self):
        if self.warranty_expiry_date and self.purchase_date:
            if self.warranty_expiry_date < self.purchase_date:
                raise ValidationError(
                    "Warranty expiry date cannot be before purchase date."
                )

    def save(self, *args, **kwargs):
        self.full_clean(exclude=[f.name for f in self._meta.fields if f.name not in
                                  ("warranty_expiry_date", "purchase_date")])
        super().save(*args, **kwargs)

    @property
    def is_available(self):
        return self.status == AssetStatus.AVAILABLE

    @property
    def current_assignment(self):
        return self.assignments.filter(returned_at__isnull=True).first()


class AssetAssignment(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="asset_assignments"
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="assignments_made"
    )
    assigned_at = models.DateTimeField(default=timezone.now)
    expected_return_date = models.DateField(blank=True, null=True)
    returned_at = models.DateTimeField(blank=True, null=True)
    return_condition_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-assigned_at"]
        constraints = [
            # Ensures only one *active* (not yet returned) assignment per asset
            models.UniqueConstraint(
                fields=["asset"],
                condition=models.Q(returned_at__isnull=True),
                name="unique_active_assignment_per_asset",
            )
        ]

    def __str__(self):
        return f"{self.asset.asset_code} -> {self.employee}"

    @property
    def is_active(self):
        return self.returned_at is None


class MaintenanceRecord(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="maintenance_records")
    scheduled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="maintenance_scheduled"
    )
    reason = models.TextField()
    scheduled_date = models.DateField()
    completed_date = models.DateField(blank=True, null=True)
    is_completed = models.BooleanField(default=False)
    cost = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    class Meta:
        ordering = ["-scheduled_date"]

    def __str__(self):
        return f"Maintenance: {self.asset.asset_code} ({self.scheduled_date})"


class SupportTicket(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket_number = models.CharField(max_length=30, unique=True, editable=False, db_index=True)
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tickets_raised"
    )
    asset = models.ForeignKey(
        Asset, on_delete=models.SET_NULL, null=True, blank=True, related_name="tickets"
    )
    category = models.CharField(max_length=30, choices=TicketCategory.choices)
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM)
    subject = models.CharField(max_length=255)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=TicketStatus.choices, default=TicketStatus.OPEN)
    assigned_engineer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="tickets_assigned"
    )
    resolution_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.ticket_number} - {self.subject}"

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            self.ticket_number = self._generate_ticket_number()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_ticket_number():
        return f"TKT-{uuid.uuid4().hex[:10].upper()}"

    @property
    def is_closed(self):
        return self.status == TicketStatus.CLOSED

    @property
    def resolution_time(self):
        """Returns timedelta between creation and closure, or None."""
        if self.closed_at:
            return self.closed_at - self.created_at
        return None


class SoftwareLicense(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    software_name = models.CharField(max_length=200)
    license_key = models.CharField(max_length=255, unique=True)
    vendor = models.CharField(max_length=200, blank=True)
    license_type = models.CharField(max_length=20, choices=LicenseType.choices)
    purchase_date = models.DateField()
    expiry_date = models.DateField(blank=True, null=True)
    assigned_employee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="software_licenses"
    )
    status = models.CharField(
        max_length=20, choices=LicenseStatus.choices, default=LicenseStatus.UNASSIGNED
    )
    seats = models.PositiveIntegerField(default=1)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.software_name} ({self.license_key})"

    def clean(self):
        if self.expiry_date and self.purchase_date and self.expiry_date < self.purchase_date:
            raise ValidationError("Expiry date cannot be before purchase date.")

    @property
    def is_expired(self):
        return bool(self.expiry_date and self.expiry_date < timezone.now().date())

    @property
    def is_expiring_soon(self, days=30):
        if not self.expiry_date:
            return False
        delta = self.expiry_date - timezone.now().date()
        return 0 <= delta.days <= days


class AuditLog(TimeStampedModel):
    """Generic audit trail for key actions across the module."""

    class Action(models.TextChoices):
        ASSET_CREATED = "ASSET_CREATED", "Asset Created"
        ASSET_ASSIGNED = "ASSET_ASSIGNED", "Asset Assigned"
        ASSET_RETURNED = "ASSET_RETURNED", "Asset Returned"
        MAINTENANCE_SCHEDULED = "MAINTENANCE_SCHEDULED", "Maintenance Scheduled"
        TICKET_CREATED = "TICKET_CREATED", "Ticket Created"
        TICKET_RESOLVED = "TICKET_RESOLVED", "Ticket Resolved"
        TICKET_CLOSED = "TICKET_CLOSED", "Ticket Closed"
        LICENSE_ASSIGNED = "LICENSE_ASSIGNED", "License Assigned"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    action = models.CharField(max_length=40, choices=Action.choices)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="audit_logs"
    )
    target_type = models.CharField(max_length=100)
    target_id = models.CharField(max_length=64)
    description = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.target_type}:{self.target_id}"
