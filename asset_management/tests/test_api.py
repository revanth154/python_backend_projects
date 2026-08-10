from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from asset_management.models import Asset, AssetCategory, AssetStatus, SupportTicket

User = get_user_model()


def make_user(username, role=None, is_staff=False):
    user = User.objects.create_user(username=username, password="pass123")
    if role:
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
    return user


class AssetAPITests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin1", role="Admin")
        self.employee = make_user("emp1", role="Employee")

    def test_create_asset_as_admin(self):
        self.client.force_authenticate(self.admin)
        payload = {
            "asset_code": "API-001",
            "name": "Laptop",
            "category": AssetCategory.LAPTOP,
            "purchase_date": "2024-01-01",
        }
        resp = self.client.post("/api/v1/assets/", payload)
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)
        self.assertEqual(resp.data["status"], AssetStatus.AVAILABLE)

    def test_create_asset_as_employee_forbidden(self):
        self.client.force_authenticate(self.employee)
        payload = {
            "asset_code": "API-002", "name": "Laptop", "category": AssetCategory.LAPTOP,
            "purchase_date": "2024-01-01",
        }
        resp = self.client.post("/api/v1/assets/", payload)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_duplicate_asset_code_rejected(self):
        self.client.force_authenticate(self.admin)
        payload = {
            "asset_code": "API-003", "name": "Laptop", "category": AssetCategory.LAPTOP,
            "purchase_date": "2024-01-01",
        }
        self.client.post("/api/v1/assets/", payload)
        resp = self.client.post("/api/v1/assets/", payload)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_assets(self):
        self.client.force_authenticate(self.employee)
        Asset.objects.create(
            asset_code="API-004", name="Monitor", category=AssetCategory.MONITOR,
            purchase_date=date(2024, 1, 1)
        )
        resp = self.client.get("/api/v1/assets/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_get_asset_detail(self):
        self.client.force_authenticate(self.employee)
        asset = Asset.objects.create(
            asset_code="API-005", name="Monitor", category=AssetCategory.MONITOR,
            purchase_date=date(2024, 1, 1)
        )
        resp = self.client.get(f"/api/v1/assets/{asset.pk}/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["asset_code"], "API-005")

    def test_delete_asset_as_admin(self):
        self.client.force_authenticate(self.admin)
        asset = Asset.objects.create(
            asset_code="API-006", name="Monitor", category=AssetCategory.MONITOR,
            purchase_date=date(2024, 1, 1)
        )
        resp = self.client.delete(f"/api/v1/assets/{asset.pk}/")
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)


class AssetAssignmentAPITests(APITestCase):
    def setUp(self):
        self.admin = make_user("admin2", role="Admin")
        self.employee = make_user("emp2", role="Employee")
        self.asset = Asset.objects.create(
            asset_code="ASG-001", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )

    def test_assign_asset(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.post("/api/v1/assets/assign/", {
            "asset_id": str(self.asset.pk), "employee_id": self.employee.pk,
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, AssetStatus.ASSIGNED)

    def test_assign_already_assigned_asset_fails(self):
        self.client.force_authenticate(self.admin)
        self.client.post("/api/v1/assets/assign/", {
            "asset_id": str(self.asset.pk), "employee_id": self.employee.pk,
        })
        other_emp = make_user("emp3", role="Employee")
        resp = self.client.post("/api/v1/assets/assign/", {
            "asset_id": str(self.asset.pk), "employee_id": other_emp.pk,
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_return_asset(self):
        self.client.force_authenticate(self.admin)
        self.client.post("/api/v1/assets/assign/", {
            "asset_id": str(self.asset.pk), "employee_id": self.employee.pk,
        })
        resp = self.client.put("/api/v1/assets/return/", {"asset_id": str(self.asset.pk)})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.asset.refresh_from_db()
        self.assertEqual(self.asset.status, AssetStatus.AVAILABLE)

    def test_my_assets_lists_only_own(self):
        self.client.force_authenticate(self.admin)
        self.client.post("/api/v1/assets/assign/", {
            "asset_id": str(self.asset.pk), "employee_id": self.employee.pk,
        })
        self.client.force_authenticate(self.employee)
        resp = self.client.get("/api/v1/assets/my-assets/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)


class SupportTicketAPITests(APITestCase):
    def setUp(self):
        self.employee = make_user("emp4", role="Employee")
        self.engineer = make_user("eng1", role="IT Team")

    def test_create_ticket(self):
        self.client.force_authenticate(self.employee)
        resp = self.client.post("/api/v1/support/tickets/", {
            "category": "HARDWARE", "priority": "LOW",
            "subject": "Mouse not working", "description": "desc",
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED, resp.data)

    def test_critical_ticket_without_engineer_fails(self):
        self.client.force_authenticate(self.employee)
        resp = self.client.post("/api/v1/support/tickets/", {
            "category": "HARDWARE", "priority": "CRITICAL",
            "subject": "Server down", "description": "desc",
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_employee_only_sees_own_tickets(self):
        other = make_user("emp5", role="Employee")
        SupportTicket.objects.create(
            employee=other, category="HARDWARE", priority="LOW",
            subject="Other ticket", description="desc",
        )
        self.client.force_authenticate(self.employee)
        resp = self.client.get("/api/v1/support/tickets/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 0)

    def test_close_ticket(self):
        self.client.force_authenticate(self.employee)
        create_resp = self.client.post("/api/v1/support/tickets/", {
            "category": "SOFTWARE", "priority": "MEDIUM",
            "subject": "Bug", "description": "desc",
        })
        ticket_id = create_resp.data["id"]

        self.client.force_authenticate(self.engineer)
        resp = self.client.put(f"/api/v1/support/tickets/{ticket_id}/close/", {
            "resolution_notes": "Fixed it",
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["status"], "CLOSED")

    def test_cannot_edit_closed_ticket(self):
        self.client.force_authenticate(self.employee)
        create_resp = self.client.post("/api/v1/support/tickets/", {
            "category": "SOFTWARE", "priority": "MEDIUM",
            "subject": "Bug", "description": "desc",
        })
        ticket_id = create_resp.data["id"]

        self.client.force_authenticate(self.engineer)
        self.client.put(f"/api/v1/support/tickets/{ticket_id}/close/", {})

        resp = self.client.put(f"/api/v1/support/tickets/{ticket_id}/", {
            "category": "SOFTWARE", "priority": "MEDIUM",
            "subject": "Changed", "description": "desc2", "status": "OPEN",
            "resolution_notes": "",
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class DashboardAPITests(APITestCase):
    def test_dashboard_requires_auth(self):
        resp = self.client.get("/api/v1/dashboard/")
        self.assertIn(resp.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_dashboard_returns_summary(self):
        user = make_user("dashuser", role="Employee")
        self.client.force_authenticate(user)
        resp = self.client.get("/api/v1/dashboard/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("total_assets", resp.data)
        self.assertIn("assets_by_category", resp.data)


class ReportsAPITests(APITestCase):
    def setUp(self):
        self.admin = make_user("repadmin", role="Admin")
        Asset.objects.create(
            asset_code="REP-001", name="Laptop", category=AssetCategory.LAPTOP,
            purchase_date=date(2024, 1, 1),
        )

    def test_asset_report_json(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/v1/reports/assets/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("total_assets", resp.data)

    def test_asset_report_csv(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/v1/reports/assets/?export=csv")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp["Content-Type"], "text/csv")

    def test_support_report_json(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/v1/reports/support/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("tickets_by_priority", resp.data)

    def test_license_report_excel(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/v1/reports/licenses/?export=excel")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("spreadsheetml", resp["Content-Type"])

    def test_asset_report_pdf(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/v1/reports/assets/?export=pdf")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp["Content-Type"], "application/pdf")

    def test_reports_forbidden_for_employee(self):
        employee = make_user("repemp", role="Employee")
        self.client.force_authenticate(employee)
        resp = self.client.get("/api/v1/reports/assets/")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
