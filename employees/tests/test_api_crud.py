import os
from unittest.mock import patch
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from accounts.models import User
from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll
from attendance.models import Attendance

class APICRUDTests(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test stability
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        # Create department
        self.dept = Department.objects.create(name="Engineering", description="Eng Dept")

        # Create Admin
        self.admin_user = User.objects.create_user(
            email="admin@company.local", username="admin@company.local",
            employee_id="ADM001", role="ADMIN", password="testpassword123"
        )
        self.admin_emp = Employee.objects.create(
            employee_id="ADM001", first_name="Admin", last_name="User",
            email="admin@company.local", phone="1234567890", salary=800000.00,
            joining_date="2026-01-01", designation="Director", department=self.dept, status="active"
        )

        # Create Employee user/profile
        self.emp_user = User.objects.create_user(
            email="emp@company.local", username="emp@company.local",
            employee_id="EMP001", role="EMPLOYEE", password="testpassword123"
        )
        self.emp = Employee.objects.create(
            employee_id="EMP001", first_name="John", last_name="Doe",
            email="emp@company.local", phone="2222222222", salary=500000.00,
            joining_date="2026-01-01", designation="Developer", department=self.dept, status="active"
        )

        # Create payroll and attendance records
        self.payroll = Payroll.objects.create(employee=self.emp, month="2026-06", net_salary=500000.00)
        self.attendance = Attendance.objects.create(employee=self.emp, date="2026-07-15", status="present")

    def tearDown(self):
        self.throttle_patcher.stop()

    # ================= USER VIEWSET CRUD =================
    def test_user_crud(self):
        self.client.force_authenticate(user=self.admin_user)
        url_list = reverse('user-v1-list')

        # 1. Create User
        user_data = {
            "email": "newuser@company.local",
            "employee_id": "EMP005",
            "phone": "5555555555",
            "role": "EMPLOYEE",
            "password": "newpassword123"
        }
        response = self.client.post(url_list, user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user_id = response.data['data']['id']

        # 2. Get User Detail
        url_detail = reverse('user-v1-detail', args=[user_id])
        response = self.client.get(url_detail)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # 3. Update User
        update_data = {"phone": "7777777777"}
        response = self.client.patch(url_detail, update_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['phone'], "7777777777")

        # 4. Delete User
        response = self.client.delete(url_detail)
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT])

    # ================= PAYROLL VIEWSET CRUD =================
    def test_payroll_crud(self):
        self.client.force_authenticate(user=self.admin_user)
        url_list = reverse('payroll-v1-list')

        # 1. Create Payroll
        payroll_data = {
            "employee": self.emp.id,
            "month": "2026-07",
            "net_salary": 500000.00
        }
        response = self.client.post(url_list, payroll_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        payroll_id = response.data['data']['id']

        # 2. Get Payroll Detail
        url_detail = reverse('payroll-v1-detail', args=[payroll_id])
        response = self.client.get(url_detail)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # 3. Update Payroll
        update_data = {"net_salary": 520000.00}
        response = self.client.patch(url_detail, update_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(float(response.data['data']['net_salary']), 520000.00)

        # 4. Delete Payroll
        response = self.client.delete(url_detail)
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT])

    # ================= ATTENDANCE VIEWSET CRUD =================
    def test_attendance_crud(self):
        self.client.force_authenticate(user=self.admin_user)
        url_list = reverse('attendance-v1-list')

        # 1. Create Attendance
        att_data = {
            "employee": self.emp.id,
            "date": "2026-07-16",
            "status": "absent"
        }
        response = self.client.post(url_list, att_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        att_id = response.data['data']['id']

        # 2. Get Attendance Detail
        url_detail = reverse('attendance-v1-detail', args=[att_id])
        response = self.client.get(url_detail)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # 3. Update Attendance
        update_data = {"status": "present"}
        response = self.client.patch(url_detail, update_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['status'], "present")

        # 4. Delete Attendance
        response = self.client.delete(url_detail)
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT])
