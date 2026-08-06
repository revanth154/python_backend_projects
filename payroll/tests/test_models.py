from django.db import IntegrityError
from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll


class PayrollModelTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
        )

    def test_payroll_created_successfully(self):

        self.assertEqual(
            self.payroll.employee,
            self.employee,
        )

        self.assertEqual(
            self.payroll.month,
            7,
        )

        self.assertEqual(
            self.payroll.year,
            2026,
        )

        self.assertEqual(
            self.payroll.basic_salary,
            50000,
        )

        self.assertEqual(
            self.payroll.allowances,
            5000,
        )

        self.assertEqual(
            self.payroll.deductions,
            1000,
        )

        self.assertEqual(
            self.payroll.net_salary,
            54000,
        )

    def test_generated_at_is_created(self):

        self.assertIsNotNone(
            self.payroll.generated_at,
        )

    def test_string_representation(self):

        self.assertEqual(
            str(self.payroll),
            "EMP001 - 7/2026",
        )

    def test_default_allowances(self):

        payroll = Payroll.objects.create(
            employee=self.employee,
            month=8,
            year=2026,
            basic_salary=50000,
            deductions=1000,
            net_salary=49000,
        )

        self.assertEqual(
            payroll.allowances,
            0,
        )

    def test_meta_db_table(self):

        self.assertEqual(
            Payroll._meta.db_table,
            "payroll",
        )

    def test_meta_ordering(self):

        self.assertEqual(
            Payroll._meta.ordering,
            ["-year", "-month"],
        )

    def test_unique_employee_month_year(self):

        with self.assertRaises(IntegrityError):

            Payroll.objects.create(
                employee=self.employee,
                month=7,
                year=2026,
                basic_salary=50000,
                allowances=5000,
                deductions=1000,
                net_salary=54000,
            )