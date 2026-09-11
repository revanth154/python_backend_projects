"""
Module 6 / Practical Task 4: permission test suite.

Admin  -> full access
HR     -> cannot delete
Employee -> can view own profile, cannot view others
"""
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from employees.tests.factories import make_department, make_employee, make_user


class PermissionTestSuite(APITestCase):
    def setUp(self):
        self.department = make_department(name="PermDept", code="PRM")
        self.admin = make_user(role="ADMIN", username="perm_admin")
        self.hr = make_user(role="HR", username="perm_hr")
        self.employee_user = make_user(role="EMPLOYEE", username="perm_emp")
        self.other_employee_user = make_user(role="EMPLOYEE", username="perm_emp2")
        self.own_employee = make_employee(department=self.department, user=self.employee_user, employee_id="PERMOWN1")
        self.other_employee = make_employee(department=self.department, user=self.other_employee_user, employee_id="PERMOTH1")

    def auth(self, user):
        access = AccessToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    # --- Admin: full access ---
    def test_admin_full_access_create(self):
        self.auth(self.admin)
        payload = {
            "employee_id": "PERMADM1", "first_name": "A", "last_name": "B",
            "email": "admin.created@example.com", "department": self.department.id,
            "salary": "10000.00", "joining_date": "2024-01-01",
        }
        response = self.client.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_admin_full_access_delete(self):
        self.auth(self.admin)
        response = self.client.delete(f"/api/v1/employees/{self.other_employee.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_full_access_update(self):
        self.auth(self.admin)
        response = self.client.patch(f"/api/v1/employees/{self.other_employee.id}/", {"salary": "99999.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # --- HR: cannot delete ---
    def test_hr_cannot_delete(self):
        self.auth(self.hr)
        response = self.client.delete(f"/api/v1/employees/{self.other_employee.id}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_can_update(self):
        self.auth(self.hr)
        response = self.client.patch(f"/api/v1/employees/{self.other_employee.id}/", {"salary": "12345.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_hr_can_create(self):
        self.auth(self.hr)
        payload = {
            "employee_id": "PERMHR1", "first_name": "H", "last_name": "R",
            "email": "hr.created@example.com", "department": self.department.id,
            "salary": "20000.00", "joining_date": "2024-01-01",
        }
        response = self.client.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    # --- Employee: own profile only ---
    def test_employee_can_view_own_profile(self):
        self.auth(self.employee_user)
        response = self.client.get(f"/api/v1/employees/{self.own_employee.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_cannot_view_others_profile(self):
        self.auth(self.employee_user)
        response = self.client.get(f"/api/v1/employees/{self.other_employee.id}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_cannot_create(self):
        self.auth(self.employee_user)
        payload = {
            "employee_id": "PERMEMP1", "first_name": "E", "last_name": "F",
            "email": "emp.created@example.com", "department": self.department.id,
            "salary": "15000.00", "joining_date": "2024-01-01",
        }
        response = self.client.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_cannot_delete(self):
        self.auth(self.employee_user)
        response = self.client.delete(f"/api/v1/employees/{self.own_employee.id}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
