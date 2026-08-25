from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth.models import User

from employee.models import Employee, Department, Designation
from payroll.services.payroll_service import PayrollService
from payroll.models import PayrollRun
from common.exceptions import ValidationFailure


class PayrollServiceTests(TestCase):
    def setUp(self):
        dept = Department.objects.create(name="Sales", code="SAL")
        designation = Designation.objects.create(title="Rep", department=dept)
        user = User.objects.create(username="asmith", first_name="Ann", last_name="Smith")
        self.employee = Employee.objects.create(
            employee_code="SAL-0001", user=user, department=dept, designation=designation,
            date_joined=date(2024, 1, 1), base_salary=Decimal("4000.00"),
        )

    def test_run_payroll_creates_one_run_per_period(self):
        service = PayrollService()
        run = service.run_payroll_for_period(date(2026, 3, 1), date(2026, 3, 31))
        self.assertEqual(run.status, PayrollRun.Status.DRAFT)
        self.assertEqual(run.payslips.count(), 1)

    def test_cannot_run_payroll_twice_for_same_period(self):
        service = PayrollService()
        service.run_payroll_for_period(date(2026, 3, 1), date(2026, 3, 31))
        with self.assertRaises(ValidationFailure):
            service.run_payroll_for_period(date(2026, 3, 1), date(2026, 3, 31))
