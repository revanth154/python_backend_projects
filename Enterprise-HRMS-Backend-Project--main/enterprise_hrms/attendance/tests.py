from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from employees.models import Employee
from .models import Attendance

User = get_user_model()


class AttendanceAPITests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Ops', code='OPS')
        self.employee = Employee.objects.create(
            employee_id='EMP500', first_name='Op', last_name='Erator', email='op@example.com',
            phone='7777777777', dob=date(1990, 1, 1), gender='male', department=self.dept,
            designation='Ops', salary=25000, joining_date=date.today(),
        )
        self.manager = User.objects.create_user(username='mgr1', email='mgr1@example.com', password='Pass1234', role='manager')
        self.client.force_authenticate(user=self.manager)

    def test_mark_attendance(self):
        response = self.client.post('/api/v1/attendance/mark/', {
            'employee': self.employee.id, 'date': str(date.today()),
            'check_in': '09:00:00', 'check_out': '18:00:00', 'status': 'present',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_duplicate_attendance_same_day_rejected(self):
        Attendance.objects.create(employee=self.employee, date=date.today(), status='present')
        response = self.client.post('/api/v1/attendance/', {
            'employee': self.employee.id, 'date': str(date.today()), 'status': 'present',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_checkin_after_checkout_rejected(self):
        response = self.client.post('/api/v1/attendance/', {
            'employee': self.employee.id, 'date': str(date.today()),
            'check_in': '18:00:00', 'check_out': '09:00:00', 'status': 'present',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
