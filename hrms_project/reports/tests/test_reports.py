"""
Module 12: Reports - export APIs and file downloads. Also covers
the Dashboard API used for Module 11 performance measurement.
"""
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from employees.tests.factories import make_department, make_employee, make_user


class DashboardAPITests(APITestCase):
    def setUp(self):
        self.user = make_user(role="ADMIN", username="dash_admin")
        access = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        dept = make_department(name="DashDept", code="DSH")
        for i in range(5):
            make_employee(department=dept, employee_id=f"DASHEMP{i}", salary=10000 + i * 1000)

    def test_dashboard_returns_expected_keys(self):
        response = self.client.get("/api/v1/reports/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in ["total_employees", "active_employees", "total_departments", "average_salary", "employees_per_department"]:
            self.assertIn(key, response.data)

    def test_dashboard_counts_are_correct(self):
        response = self.client.get("/api/v1/reports/dashboard/")
        self.assertEqual(response.data["total_employees"], 5)

    def test_dashboard_requires_authentication(self):
        self.client.credentials()
        response = self.client.get("/api/v1/reports/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class EmployeeExportAPITests(APITestCase):
    def setUp(self):
        self.admin = make_user(role="ADMIN", username="export_admin")
        self.employee_user = make_user(role="EMPLOYEE", username="export_emp")
        dept = make_department(name="ExportDept", code="EXP")
        make_employee(department=dept, employee_id="EXPEMP1")

    def test_admin_can_export_csv(self):
        access = AccessToken.for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.get("/api/v1/reports/employees/export/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv")
        content = response.content.decode()
        self.assertIn("EXPEMP1", content)

    def test_employee_cannot_export_csv(self):
        access = AccessToken.for_user(self.employee_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.get("/api/v1/reports/employees/export/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
