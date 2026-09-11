"""
Module 4 / Practical Task 3: API tests for Employee & Department
endpoints - valid, invalid, unauthorized, permission-denied and
bad-data requests.
"""
from datetime import date

from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from employees.models import Department, Employee
from employees.tests.factories import make_department, make_employee, make_user


class BaseAPITestCase(APITestCase):
    def authenticate(self, user):
        token = RefreshToken.for_user(user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")


class EmployeeAPITests(BaseAPITestCase):
    def setUp(self):
        self.admin = make_user(role="ADMIN", username="admin1")
        self.hr = make_user(role="HR", username="hr1")
        self.employee_user = make_user(role="EMPLOYEE", username="emp1")
        self.department = make_department(name="Engineering", code="ENG")

    def test_list_employees_requires_authentication(self):
        response = self.client.get("/api/v1/employees/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_can_create_employee_valid_request(self):
        self.authenticate(self.admin)
        payload = {
            "employee_id": "EMP9001",
            "first_name": "Jane",
            "last_name": "Doe",
            "email": "jane.doe@example.com",
            "department": self.department.id,
            "salary": "55000.00",
            "joining_date": "2024-01-15",
        }
        response = self.client.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Employee.objects.filter(employee_id="EMP9001").exists())

    def test_create_employee_invalid_data_missing_fields(self):
        self.authenticate(self.admin)
        response = self.client.post("/api/v1/employees/", {"first_name": "OnlyFirst"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_employee_invalid_negative_salary(self):
        self.authenticate(self.admin)
        payload = {
            "employee_id": "EMP9002", "first_name": "Bad", "last_name": "Salary",
            "email": "bad.salary@example.com", "department": self.department.id,
            "salary": "-100.00", "joining_date": "2024-01-15",
        }
        response = self.client.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_employee_role_cannot_create_employee_permission_denied(self):
        self.authenticate(self.employee_user)
        payload = {
            "employee_id": "EMP9003", "first_name": "No", "last_name": "Access",
            "email": "no.access@example.com", "department": self.department.id,
            "salary": "40000.00", "joining_date": "2024-01-15",
        }
        response = self.client.post("/api/v1/employees/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_cannot_delete_employee_permission_denied(self):
        emp = make_employee(department=self.department)
        self.authenticate(self.hr)
        response = self.client.delete(f"/api/v1/employees/{emp.id}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Employee.objects.filter(pk=emp.pk).exists())

    def test_admin_can_delete_employee(self):
        emp = make_employee(department=self.department)
        self.authenticate(self.admin)
        response = self.client.delete(f"/api/v1/employees/{emp.id}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Employee.objects.filter(pk=emp.pk).exists())

    def test_update_employee_valid(self):
        emp = make_employee(department=self.department, salary=30000)
        self.authenticate(self.hr)
        response = self.client.patch(f"/api/v1/employees/{emp.id}/", {"salary": "35000.00"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        emp.refresh_from_db()
        self.assertEqual(str(emp.salary), "35000.00")

    def test_employee_can_view_own_profile(self):
        emp = make_employee(department=self.department, user=self.employee_user)
        self.authenticate(self.employee_user)
        response = self.client.get("/api/v1/employees/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["employee_id"], emp.employee_id)

    def test_employee_cannot_view_others_in_list(self):
        make_employee(department=self.department, user=self.employee_user)
        other_user = make_user(role="EMPLOYEE", username="emp2")
        make_employee(department=self.department, user=other_user)
        self.authenticate(self.employee_user)
        response = self.client.get("/api/v1/employees/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [row["employee_id"] for row in response.data["results"]]
        self.assertEqual(len(ids), 1)

    def test_pagination_on_employee_list(self):
        self.authenticate(self.admin)
        for i in range(15):
            make_employee(department=self.department, employee_id=f"EMPPG{i:03d}")
        response = self.client.get("/api/v1/employees/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("next", response.data)
        self.assertEqual(len(response.data["results"]), 10)

    def test_search_endpoint(self):
        make_employee(department=self.department, first_name="Special", employee_id="EMPSRCH1")
        self.authenticate(self.admin)
        response = self.client.get("/api/v1/employees/?search=Special")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)


class DepartmentAPITests(BaseAPITestCase):
    def setUp(self):
        self.admin = make_user(role="ADMIN", username="admin2")

    def test_create_department_valid(self):
        self.authenticate(self.admin)
        response = self.client.post("/api/v1/departments/", {"name": "Finance", "code": "FIN"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_duplicate_department_invalid(self):
        make_department(name="Finance", code="FIN")
        self.authenticate(self.admin)
        response = self.client.post("/api/v1/departments/", {"name": "Finance", "code": "FIN2"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
