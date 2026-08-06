from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll
from payroll.serializers import PayrollSerializer
from payroll.services.payroll_service import PayrollService


class PayrollServiceTest(TestCase):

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

    def test_create_payroll(self):

        serializer = PayrollSerializer(
            data={
                "employee": self.employee.id,
                "month": 7,
                "year": 2026,
                "basic_salary": "50000.00",
                "allowances": "5000.00",
                "deductions": "1000.00",
            }
        )

        self.assertTrue(serializer.is_valid())

        payroll = PayrollService.create_payroll(serializer)

        self.assertEqual(
            payroll.net_salary,
            54000,
        )

    def test_update_payroll(self):

        payroll = Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
        )

        serializer = PayrollSerializer(
            payroll,
            data={
                "employee": self.employee.id,
                "month": 7,
                "year": 2026,
                "basic_salary": "60000.00",
                "allowances": "4000.00",
                "deductions": "2000.00",
            },
        )

        self.assertTrue(serializer.is_valid())

        payroll = PayrollService.update_payroll(serializer)

        self.assertEqual(
            payroll.net_salary,
            62000,
        )

    def test_delete_payroll(self):

        payroll = Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
        )

        PayrollService.delete_payroll(payroll)

        self.assertEqual(
            Payroll.objects.count(),
            0,
        )

    def test_payroll_summary(self):

        Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
        )

        summary = PayrollService.payroll_summary()

        self.assertEqual(
            summary["total_salary"],
            54000,
        )