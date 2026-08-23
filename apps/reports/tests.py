from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from apps.authentication.models import User


class ReportExportTests(APITestCase):
    def setUp(self):
        self.hr = User.objects.create_user(username="hr_rep", email="hr_rep@example.com", password="StrongPass123!", role="HR")
        resp = self.client.post(reverse("auth-login"), {"username": "hr_rep", "password": "StrongPass123!"})
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + resp.data["access"])

    def test_employee_csv_export(self):
        response = self.client.get(reverse("report-employees", args=["csv"]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv")

    def test_unsupported_format(self):
        response = self.client.get(reverse("report-employees", args=["xml"]))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
