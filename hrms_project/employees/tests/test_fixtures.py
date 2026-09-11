"""
Module 8 / Practical Task 6: verifies the shipped fixtures load
correctly and contain the expected volume of test data.
"""
from django.test import TestCase

from employees.models import Department, Employee


class FixtureLoadTests(TestCase):
    fixtures = ["departments.json", "employees.json", "users.json"]

    def test_ten_departments_loaded(self):
        self.assertEqual(Department.objects.count(), 10)

    def test_one_hundred_employees_loaded(self):
        self.assertEqual(Employee.objects.count(), 100)

    def test_five_managers_loaded(self):
        self.assertEqual(Employee.objects.filter(is_manager=True).count(), 5)

    def test_employees_distributed_across_departments(self):
        for dept in Department.objects.all():
            self.assertGreater(dept.employees.count(), 0)
