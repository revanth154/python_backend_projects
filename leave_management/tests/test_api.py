from datetime import date, timedelta

from rest_framework import status
from rest_framework.test import APITestCase

from leave_management.models import LeaveRequest
from leave_management.services import LeaveService
from .factories import make_department, make_employee, make_leave_type, future_weekday


class ApplyLeaveAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.manager = make_employee('mgrapi', role='MANAGER', department=self.dept)
        self.employee = make_employee('empapi', department=self.dept, manager=self.manager)
        self.leave_type = make_leave_type(code='CL', quota=12)
        self.client.force_authenticate(user=self.employee.user)

    def test_apply_leave_success(self):
        start = future_weekday(5)
        end = start + timedelta(days=1)
        response = self.client.post('/api/v1/leaves/apply/', {
            'leave_type': self.leave_type.id,
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
            'reason': 'Family event',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'PENDING')

    def test_apply_leave_end_before_start_fails(self):
        start = future_weekday(5)
        end = start - timedelta(days=1)
        response = self.client.post('/api/v1/leaves/apply/', {
            'leave_type': self.leave_type.id,
            'start_date': start.isoformat(),
            'end_date': end.isoformat(),
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_apply_leave_requires_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.post('/api/v1/leaves/apply/', {
            'leave_type': self.leave_type.id,
            'start_date': date.today().isoformat(),
            'end_date': date.today().isoformat(),
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_my_leaves_lists_only_own_requests(self):
        LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(10), end_date=future_weekday(10) + timedelta(days=1),
        )
        response = self.client.get('/api/v1/leaves/my-leaves/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_my_balance_returns_summary(self):
        LeaveService.get_or_create_balance(self.employee, self.leave_type, date.today().year)
        response = self.client.get('/api/v1/leaves/my-balance/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class ApproveRejectAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.manager = make_employee('mgrapi2', role='MANAGER', department=self.dept)
        self.hr = make_employee('hrapi2', role='HR', department=self.dept)
        self.employee = make_employee('empapi2', department=self.dept, manager=self.manager)
        self.leave_type = make_leave_type(code='EL', quota=15)
        self.leave_request = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(20), end_date=future_weekday(20) + timedelta(days=1),
        )

    def test_manager_can_approve_team_request(self):
        self.client.force_authenticate(user=self.manager.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/approve/', {
            'comments': 'Looks fine',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'MANAGER_APPROVED')

    def test_manager_cannot_approve_other_teams_request(self):
        other_manager = make_employee('othermgr', role='MANAGER', department=self.dept)
        self.client.force_authenticate(user=other_manager.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/approve/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_can_reject_request(self):
        self.client.force_authenticate(user=self.manager.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/reject/', {
            'comments': 'Peak season',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'REJECTED')

    def test_hr_final_approve_after_manager_approval(self):
        LeaveService.approve_leave(self.leave_request, approver=self.manager, level='MANAGER')
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/final-approve/', {
            'comments': 'Approved by HR',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'APPROVED')

    def test_employee_cannot_final_approve(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/final-approve/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class CancelLeaveAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.employee = make_employee('empcancel', department=self.dept)
        self.other_employee = make_employee('otheremp', department=self.dept)
        self.leave_type = make_leave_type(code='CL', quota=12)
        self.leave_request = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(30), end_date=future_weekday(30) + timedelta(days=1),
        )

    def test_owner_can_cancel(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'CANCELLED')

    def test_non_owner_cannot_cancel(self):
        self.client.force_authenticate(user=self.other_employee.user)
        response = self.client.put(f'/api/v1/leaves/{self.leave_request.id}/cancel/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class FilteringAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.hr = make_employee('hrfilter', role='HR', department=self.dept)
        self.employee = make_employee('empfilter', department=self.dept)
        self.cl = make_leave_type(name='Casual Leave', code='CL', quota=12)
        self.sl = make_leave_type(name='Sick Leave', code='SL', quota=10)
        LeaveService.apply_leave(
            employee=self.employee, leave_type=self.cl,
            start_date=future_weekday(40), end_date=future_weekday(40) + timedelta(days=1),
        )
        LeaveService.apply_leave(
            employee=self.employee, leave_type=self.sl,
            start_date=future_weekday(50), end_date=future_weekday(50) + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.hr.user)

    def test_filter_by_leave_type(self):
        response = self.client.get('/api/v1/leaves/?leave_type=SL')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)

    def test_filter_by_status(self):
        response = self.client.get('/api/v1/leaves/?status=PENDING')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)

    def test_filter_by_employee(self):
        response = self.client.get(f'/api/v1/leaves/?employee={self.employee.employee_code}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
