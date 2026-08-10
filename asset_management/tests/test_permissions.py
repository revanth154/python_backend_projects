from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APITestCase

from asset_management.models import Asset, AssetCategory, SoftwareLicense, LicenseType
from asset_management.permissions import get_user_role, has_role, ROLE_ADMIN, ROLE_IT_TEAM, ROLE_HR, ROLE_EMPLOYEE

User = get_user_model()


def make_user(username, role=None, is_superuser=False):
    user = User.objects.create_user(username=username, password="pass123", is_superuser=is_superuser)
    if role:
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
    return user


class RoleResolutionTests(APITestCase):
    def test_superuser_resolves_to_admin(self):
        user = make_user("su1", is_superuser=True)
        self.assertEqual(get_user_role(user), ROLE_ADMIN)

    def test_group_membership_resolves_role(self):
        user = make_user("hr1", role=ROLE_HR)
        self.assertEqual(get_user_role(user), ROLE_HR)

    def test_default_role_is_employee(self):
        user = make_user("plain1")
        self.assertEqual(get_user_role(user), ROLE_EMPLOYEE)

    def test_has_role_helper(self):
        user = make_user("it1", role=ROLE_IT_TEAM)
        self.assertTrue(has_role(user, ROLE_ADMIN, ROLE_IT_TEAM))
        self.assertFalse(has_role(user, ROLE_HR))


class AssetPermissionAPITests(APITestCase):
    def setUp(self):
        self.admin = make_user("padmin", role=ROLE_ADMIN)
        self.it_team = make_user("pit", role=ROLE_IT_TEAM)
        self.hr = make_user("phr", role=ROLE_HR)
        self.employee = make_user("pemp", role=ROLE_EMPLOYEE)

    def _create_payload(self, code):
        return {
            "asset_code": code, "name": "Test Asset", "category": AssetCategory.LAPTOP,
            "purchase_date": "2024-01-01",
        }

    def test_admin_can_create_asset(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.post("/api/v1/assets/", self._create_payload("PERM-001"))
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_it_team_can_create_asset(self):
        self.client.force_authenticate(self.it_team)
        resp = self.client.post("/api/v1/assets/", self._create_payload("PERM-002"))
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_hr_cannot_create_asset(self):
        self.client.force_authenticate(self.hr)
        resp = self.client.post("/api/v1/assets/", self._create_payload("PERM-003"))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_cannot_create_asset(self):
        self.client.force_authenticate(self.employee)
        resp = self.client.post("/api/v1/assets/", self._create_payload("PERM-004"))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_can_read_assets(self):
        self.client.force_authenticate(self.employee)
        resp = self.client.get("/api/v1/assets/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_unauthenticated_cannot_read_assets(self):
        resp = self.client.get("/api/v1/assets/")
        self.assertIn(resp.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))


class LicensePermissionAPITests(APITestCase):
    def setUp(self):
        self.admin = make_user("ladmin", role=ROLE_ADMIN)
        self.employee = make_user("lemp", role=ROLE_EMPLOYEE)

    def test_admin_can_create_license(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.post("/api/v1/licenses/", {
            "software_name": "Zoom", "license_key": "ZM-1",
            "license_type": LicenseType.SUBSCRIPTION, "purchase_date": "2024-01-01",
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_employee_cannot_create_license(self):
        self.client.force_authenticate(self.employee)
        resp = self.client.post("/api/v1/licenses/", {
            "software_name": "Zoom", "license_key": "ZM-2",
            "license_type": LicenseType.SUBSCRIPTION, "purchase_date": "2024-01-01",
        })
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_can_read_licenses(self):
        self.client.force_authenticate(self.employee)
        resp = self.client.get("/api/v1/licenses/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
