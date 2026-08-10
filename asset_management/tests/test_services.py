from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from asset_management.models import (
    Asset, AssetStatus, AssetCategory, TicketStatus, Priority, TicketCategory,
)
from asset_management.services import asset_service, license_service

User = get_user_model()


class AssetServiceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin", password="pass")
        self.employee = User.objects.create_user(username="employee", password="pass")
        self.employee2 = User.objects.create_user(username="employee2", password="pass")

    def test_create_asset(self):
        asset = asset_service.create_asset(
            asset_code="SRV-001", name="Server", category=AssetCategory.OTHER,
            purchase_date=date(2024, 1, 1), actor=self.admin,
        )
        self.assertEqual(asset.status, AssetStatus.AVAILABLE)

    def test_create_asset_duplicate_code_fails(self):
        asset_service.create_asset(
            asset_code="SRV-002", name="Server", category=AssetCategory.OTHER,
            purchase_date=date(2024, 1, 1),
        )
        with self.assertRaises(ValidationError):
            asset_service.create_asset(
                asset_code="SRV-002", name="Server 2", category=AssetCategory.OTHER,
                purchase_date=date(2024, 1, 1),
            )

    def test_assign_asset_success(self):
        asset = asset_service.create_asset(
            asset_code="LAP-001", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        assignment = asset_service.assign_asset(
            asset=asset, employee=self.employee, assigned_by=self.admin
        )
        asset.refresh_from_db()
        self.assertEqual(asset.status, AssetStatus.ASSIGNED)
        self.assertTrue(assignment.is_active)

    def test_cannot_assign_already_assigned_asset(self):
        asset = asset_service.create_asset(
            asset_code="LAP-002", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        asset_service.assign_asset(asset=asset, employee=self.employee, assigned_by=self.admin)
        with self.assertRaises(ValidationError):
            asset_service.assign_asset(asset=asset, employee=self.employee2, assigned_by=self.admin)

    def test_cannot_assign_asset_under_maintenance(self):
        asset = asset_service.create_asset(
            asset_code="LAP-003", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        asset_service.schedule_maintenance(
            asset=asset, reason="Repair", scheduled_date=date(2024, 6, 1), scheduled_by=self.admin
        )
        with self.assertRaises(ValidationError):
            asset_service.assign_asset(asset=asset, employee=self.employee, assigned_by=self.admin)

    def test_return_asset_makes_it_available(self):
        asset = asset_service.create_asset(
            asset_code="LAP-004", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        asset_service.assign_asset(asset=asset, employee=self.employee, assigned_by=self.admin)
        asset_service.return_asset(asset=asset, returned_by=self.admin)
        asset.refresh_from_db()
        self.assertEqual(asset.status, AssetStatus.AVAILABLE)

    def test_return_asset_without_active_assignment_fails(self):
        asset = asset_service.create_asset(
            asset_code="LAP-005", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        with self.assertRaises(ValidationError):
            asset_service.return_asset(asset=asset, returned_by=self.admin)

    def test_schedule_maintenance_sets_status(self):
        asset = asset_service.create_asset(
            asset_code="LAP-006", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        asset_service.schedule_maintenance(
            asset=asset, reason="Fan noise", scheduled_date=date(2024, 6, 1), scheduled_by=self.admin
        )
        asset.refresh_from_db()
        self.assertEqual(asset.status, AssetStatus.UNDER_MAINTENANCE)

    def test_cannot_schedule_maintenance_on_assigned_asset(self):
        asset = asset_service.create_asset(
            asset_code="LAP-007", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )
        asset_service.assign_asset(asset=asset, employee=self.employee, assigned_by=self.admin)
        with self.assertRaises(ValidationError):
            asset_service.schedule_maintenance(
                asset=asset, reason="x", scheduled_date=date(2024, 6, 1), scheduled_by=self.admin
            )

    def test_asset_summary_counts(self):
        asset_service.create_asset(
            asset_code="SUM-001", name="A", category=AssetCategory.OTHER, purchase_date=date(2024, 1, 1)
        )
        summary = asset_service.asset_summary()
        self.assertIn("total_assets", summary)
        self.assertGreaterEqual(summary["total_assets"], 1)


class TicketServiceTests(TestCase):
    def setUp(self):
        self.employee = User.objects.create_user(username="emp", password="pass")
        self.engineer = User.objects.create_user(username="eng", password="pass")

    def test_create_ticket_default_open(self):
        ticket = asset_service.create_ticket(
            employee=self.employee, category=TicketCategory.HARDWARE,
            subject="Laptop won't boot", description="desc",
        )
        self.assertEqual(ticket.status, TicketStatus.OPEN)

    def test_critical_ticket_requires_engineer(self):
        with self.assertRaises(ValidationError):
            asset_service.create_ticket(
                employee=self.employee, category=TicketCategory.HARDWARE,
                subject="Server down", description="desc", priority=Priority.CRITICAL,
            )

    def test_critical_ticket_with_engineer_succeeds(self):
        ticket = asset_service.create_ticket(
            employee=self.employee, category=TicketCategory.HARDWARE,
            subject="Server down", description="desc", priority=Priority.CRITICAL,
            assigned_engineer=self.engineer,
        )
        self.assertEqual(ticket.status, TicketStatus.IN_PROGRESS)

    def test_resolve_then_close_ticket(self):
        ticket = asset_service.create_ticket(
            employee=self.employee, category=TicketCategory.SOFTWARE,
            subject="Bug", description="desc",
        )
        asset_service.resolve_ticket(ticket=ticket, resolution_notes="Fixed", resolved_by=self.engineer)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, TicketStatus.RESOLVED)

        closed = asset_service.close_ticket(ticket=ticket, closed_by=self.engineer)
        self.assertEqual(closed.status, TicketStatus.CLOSED)
        self.assertIsNotNone(closed.closed_at)

    def test_closed_ticket_cannot_be_edited(self):
        ticket = asset_service.create_ticket(
            employee=self.employee, category=TicketCategory.SOFTWARE,
            subject="Bug", description="desc",
        )
        asset_service.close_ticket(ticket=ticket, closed_by=self.engineer)
        with self.assertRaises(ValidationError):
            asset_service.update_ticket(ticket=ticket, subject="New subject")

    def test_closed_ticket_cannot_be_closed_again(self):
        ticket = asset_service.create_ticket(
            employee=self.employee, category=TicketCategory.SOFTWARE,
            subject="Bug", description="desc",
        )
        asset_service.close_ticket(ticket=ticket, closed_by=self.engineer)
        with self.assertRaises(ValidationError):
            asset_service.close_ticket(ticket=ticket, closed_by=self.engineer)

    def test_assign_ticket_moves_open_to_in_progress(self):
        ticket = asset_service.create_ticket(
            employee=self.employee, category=TicketCategory.SOFTWARE,
            subject="Bug", description="desc",
        )
        updated = asset_service.assign_ticket(ticket=ticket, engineer=self.engineer, assigned_by=self.engineer)
        self.assertEqual(updated.status, TicketStatus.IN_PROGRESS)
        self.assertEqual(updated.assigned_engineer, self.engineer)


class LicenseServiceTests(TestCase):
    def setUp(self):
        self.employee = User.objects.create_user(username="emp", password="pass")

    def test_create_license(self):
        lic = license_service.create_license(
            software_name="Slack", license_key="SLK-1", license_type="SUBSCRIPTION",
            purchase_date=date(2024, 1, 1),
        )
        self.assertEqual(lic.status, "UNASSIGNED")

    def test_assign_license_sets_active(self):
        lic = license_service.create_license(
            software_name="Slack", license_key="SLK-2", license_type="SUBSCRIPTION",
            purchase_date=date(2024, 1, 1),
        )
        lic = license_service.assign_license(license_obj=lic, employee=self.employee)
        self.assertEqual(lic.status, "ACTIVE")
        self.assertEqual(lic.assigned_employee, self.employee)

    def test_expiry_before_purchase_fails(self):
        with self.assertRaises(ValidationError):
            license_service.create_license(
                software_name="Bad", license_key="SLK-3", license_type="SUBSCRIPTION",
                purchase_date=date(2024, 1, 1), expiry_date=date(2023, 1, 1),
            )
