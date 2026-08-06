from datetime import date, timedelta
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from employees.models import Employee
from .models import LeaveRequest

User = get_user_model()


class LeaveWorkflowTests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='QA', code='QA1')
        self.employee = Employee.objects.create(
            employee_id='EMP600', first_name='Quinn', last_name='Tester', email='quinn@example.com',
            phone='8888888888', dob=date(1990, 1, 1), gender='other', department=self.dept,
            designation='QA', salary=28000, joining_date=date.today(),
        )
        self.employee_user = User.objects.create_user(username='emp1', email='emp1@example.com', password='Pass1234', role='employee')
        self.manager = User.objects.create_user(username='mgr2', email='mgr2@example.com', password='Pass1234', role='manager')
        self.hr = User.objects.create_user(username='hr2', email='hr2@example.com', password='Pass1234', role='hr')

    def test_full_leave_workflow(self):
        self.client.force_authenticate(user=self.employee_user)
        response = self.client.post('/api/v1/leaves/', {
            'employee': self.employee.id, 'leave_type': 'casual', 'reason': 'Personal',
            'start_date': str(date.today()), 'end_date': str(date.today() + timedelta(days=2)),
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        leave_id = response.data['id']

        self.client.force_authenticate(user=self.manager)
        response = self.client.post(f'/api/v1/leaves/{leave_id}/manager-approve/', {'remarks': 'ok'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['status'], 'manager_approved')

        self.client.force_authenticate(user=self.hr)
        response = self.client.post(f'/api/v1/leaves/{leave_id}/hr-approve/', {'remarks': 'approved'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['status'], 'hr_approved')

    def test_hr_cannot_approve_before_manager(self):
        leave = LeaveRequest.objects.create(
            employee=self.employee, leave_type='sick', reason='fever',
            start_date=date.today(), end_date=date.today() + timedelta(days=1),
        )
        self.client.force_authenticate(user=self.hr)
        response = self.client.post(f'/api/v1/leaves/{leave.id}/hr-approve/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_date_range_rejected(self):
        self.client.force_authenticate(user=self.employee_user)
        response = self.client.post('/api/v1/leaves/', {
            'employee': self.employee.id, 'leave_type': 'casual', 'reason': 'x',
            'start_date': str(date.today()), 'end_date': str(date.today() - timedelta(days=1)),
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
