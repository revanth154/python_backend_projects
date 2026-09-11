"""
Module 3 / Practical Task 2: Django ORM CRUD, relationships,
custom managers and custom querysets.

(Named test_views.py per the requested project layout, but focuses
on ORM-level behaviour; HTTP-level view/API behaviour lives in
test_api.py.)
"""
from datetime import date

from django.test import TestCase

from employees.models import Employee
from employees.tests.factories import make_department, make_employee


class EmployeeORMCRUDTests(TestCase):
    def test_create_employee_persists_to_db(self):
        emp = make_employee(employee_id="EMP1000")
        self.assertTrue(Employee.objects.filter(employee_id="EMP1000").exists())

    def test_update_employee(self):
        emp = make_employee(salary=40000)
        emp.salary = 45000
        emp.save()
        refreshed = Employee.objects.get(pk=emp.pk)
        self.assertEqual(refreshed.salary, 45000)

    def test_delete_employee(self):
        emp = make_employee()
        pk = emp.pk
        emp.delete()
        self.assertFalse(Employee.objects.filter(pk=pk).exists())

    def test_search_employee_by_name(self):
        make_employee(first_name="Alice", last_name="Wonder", employee_id="EMP2001")
        make_employee(first_name="Bob", last_name="Builder", employee_id="EMP2002")
        results = Employee.objects.search("Alice")
        self.assertEqual(results.count(), 1)
        self.assertEqual(results.first().first_name, "Alice")

    def test_search_employee_by_employee_id(self):
        make_employee(employee_id="EMP3001")
        results = Employee.objects.search("EMP3001")
        self.assertEqual(results.count(), 1)

    def test_filter_employee_by_department(self):
        dept_a = make_department(name="Sales", code="SAL")
        dept_b = make_department(name="Support", code="SUP")
        make_employee(department=dept_a)
        make_employee(department=dept_a)
        make_employee(department=dept_b)
        self.assertEqual(Employee.objects.in_department("Sales").count(), 2)
        self.assertEqual(Employee.objects.in_department("Support").count(), 1)

    def test_filter_active_employees(self):
        make_employee(is_active=True)
        make_employee(is_active=False)
        self.assertEqual(Employee.objects.active().count(), 1)


class RelationshipTests(TestCase):
    def test_employee_department_relationship(self):
        dept = make_department(name="R&D", code="RND")
        emp = make_employee(department=dept)
        self.assertEqual(emp.department, dept)
        self.assertIn(emp, dept.employees.all())

    def test_department_protected_on_delete_with_employees(self):
        dept = make_department()
        make_employee(department=dept)
        from django.db.models.deletion import ProtectedError
        with self.assertRaises(ProtectedError):
            dept.delete()


class CustomManagerAndQuerySetTests(TestCase):
    def test_custom_manager_create_employee(self):
        dept = make_department()
        emp = Employee.objects.create_employee(
            employee_id="EMPMGR1",
            first_name="Managed",
            last_name="Creation",
            email="managed@example.com",
            department=dept,
            salary=30000,
            joining_date=date(2022, 6, 1),
        )
        self.assertEqual(Employee.objects.get(employee_id="EMPMGR1"), emp)

    def test_custom_manager_create_employee_runs_validation(self):
        dept = make_department()
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            Employee.objects.create_employee(
                employee_id="EMPMGR2",
                first_name="Bad",
                last_name="Salary",
                email="badsalary@example.com",
                department=dept,
                salary=-500,
                joining_date=date(2022, 6, 1),
            )

    def test_custom_queryset_managers(self):
        make_employee(is_manager=True, employee_id="EMPMGRA")
        make_employee(is_manager=False, employee_id="EMPMGRB")
        self.assertEqual(Employee.objects.managers().count(), 1)

    def test_chained_queryset_methods(self):
        dept = make_department(name="Chained", code="CHN")
        make_employee(department=dept, is_active=True, first_name="Chain", employee_id="EMPCH1")
        make_employee(department=dept, is_active=False, first_name="Chain", employee_id="EMPCH2")
        results = Employee.objects.active().in_department("Chained")
        self.assertEqual(results.count(), 1)
