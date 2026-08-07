from django.test import TestCase
from accounts.models import User
from departments.models import Department
from employees.models import Employee

class FixturesTestDataTest(TestCase):
    fixtures = ['departments.json', 'employees.json', 'users.json']

    def test_fixtures_loaded_correctly(self):
        # Verify count of departments
        dept_count = Department.objects.count()
        self.assertEqual(dept_count, 10)
        
        # Verify count of employees
        # 100 regular employees + 5 managers = 105 total
        emp_count = Employee.objects.count()
        self.assertEqual(emp_count, 105)
        
        # Verify count of users
        user_count = User.objects.count()
        self.assertEqual(user_count, 105)
        
        # Verify specific roles loaded
        manager_users = User.objects.filter(role='MANAGER')
        self.assertEqual(manager_users.count(), 5)
        
        employee_users = User.objects.filter(role='EMPLOYEE')
        self.assertEqual(employee_users.count(), 100)
