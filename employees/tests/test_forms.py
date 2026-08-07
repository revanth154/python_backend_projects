from datetime import date, timedelta
from django.test import TestCase
from employees.forms import EmployeeForm
from departments.models import Department

class EmployeeFormTest(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(
            name="HR",
            description="HR Dept"
        )

    def test_valid_employee_form(self):
        form_data = {
            'employee_id': 'EMP5001',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane.doe@example.com',
            'phone': '1234567890',
            'salary': 450000.00,
            'joining_date': date.today(),
            'designation': 'HR Recruiter',
            'department': self.dept.id,
            'status': 'active'
        }
        form = EmployeeForm(data=form_data)
        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_employee_id_form(self):
        form_data = {
            'employee_id': 'INVALID_ID', # does not start with EMP
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane.doe@example.com',
            'phone': '1234567890',
            'salary': 450000.00,
            'joining_date': date.today(),
            'designation': 'HR Recruiter',
            'department': self.dept.id,
            'status': 'active'
        }
        form = EmployeeForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('employee_id', form.errors)

    def test_invalid_phone_form(self):
        form_data = {
            'employee_id': 'EMP5001',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane.doe@example.com',
            'phone': '12345', # Not 10 digits
            'salary': 450000.00,
            'joining_date': date.today(),
            'designation': 'HR Recruiter',
            'department': self.dept.id,
            'status': 'active'
        }
        form = EmployeeForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)

    def test_future_joining_date_form(self):
        future_date = date.today() + timedelta(days=1)
        form_data = {
            'employee_id': 'EMP5001',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane.doe@example.com',
            'phone': '1234567890',
            'salary': 450000.00,
            'joining_date': future_date,
            'designation': 'HR Recruiter',
            'department': self.dept.id,
            'status': 'active'
        }
        form = EmployeeForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('joining_date', form.errors)
