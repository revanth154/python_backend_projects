from datetime import date, timedelta

from rest_framework import status
from rest_framework.test import APITestCase

from leave_management.services import LeaveService
from .factories import make_department, make_employee, make_leave_type, future_weekday


class RolePermissionAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.employee = make_employee('permemp', role='EMPLOYEE', department=self.dept)
        self.manager = make_employee('permmgr', role='MANAGER', department=self.dept)
        self.hr = make_employee('permhr', role='HR', department=self.dept)
        self.admin = make_employee('permadmin', role='ADMIN', department=self.dept)
        self.leave_type = make_leave_type(code='CL', quota=12)

    def test_employee_cannot_view_all_leaves(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_cannot_view_all_leaves(self):
        self.client.force_authenticate(user=self.manager.user)
        response = self.client.get('/api/v1/leaves/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_can_view_all_leaves(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get('/api/v1/leaves/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_view_all_leaves(self):
        self.client.force_authenticate(user=self.admin.user)
        response = self.client.get('/api/v1/leaves/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_cannot_view_pending_queue(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/pending/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_can_view_pending_queue(self):
        self.client.force_authenticate(user=self.manager.user)
        response = self.client.get('/api/v1/leaves/pending/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_cannot_access_hr_report(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/report/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_can_access_report(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get('/api/v1/leaves/report/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_unauthenticated_user_blocked_everywhere(self):
        response = self.client.get('/api/v1/leaves/my-leaves/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_employee_cannot_final_approve(self):
        employee_with_leave = self.employee
        lr = LeaveService.apply_leave(
            employee=employee_with_leave, leave_type=self.leave_type,
            start_date=future_weekday(60), end_date=future_weekday(60) + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.put(f'/api/v1/leaves/{lr.id}/final-approve/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_can_final_approve(self):
        lr = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(65), end_date=future_weekday(65) + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.put(f'/api/v1/leaves/{lr.id}/final-approve/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
