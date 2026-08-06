from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from leave_management.models import LeaveBalance, LeaveRequest
from .factories import make_department, make_employee, make_leave_type


class LeaveTypeModelTests(TestCase):
    def test_create_leave_type(self):
        lt = make_leave_type(name='Sick Leave', code='SL', quota=10, is_paid=True)
        self.assertEqual(str(lt), 'Sick Leave (SL)')
        self.assertTrue(lt.is_active)
        self.assertEqual(lt.annual_quota, 10)

    def test_code_is_unique(self):
        make_leave_type(name='Casual Leave', code='CL')
        with self.assertRaises(Exception):
            make_leave_type(name='Compensatory Off', code='CL')


class LeaveBalanceModelTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.employee = make_employee('emp001', department=self.dept)
        self.leave_type = make_leave_type()

    def test_remaining_days_auto_calculated_on_save(self):
        balance = LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type,
            allocated_days=Decimal('12'), used_days=Decimal('4'), year=2026,
        )
        self.assertEqual(balance.remaining_days, Decimal('8'))

    def test_recalculate_remaining_updates_after_change(self):
        balance = LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type,
            allocated_days=Decimal('12'), used_days=Decimal('2'), year=2026,
        )
        balance.used_days = Decimal('5')
        balance.save()
        balance.refresh_from_db()
        self.assertEqual(balance.remaining_days, Decimal('7'))

    def test_unique_together_employee_leave_type_year(self):
        LeaveBalance.objects.create(
            employee=self.employee, leave_type=self.leave_type,
            allocated_days=Decimal('12'), used_days=Decimal('0'), year=2026,
        )
        with self.assertRaises(Exception):
            LeaveBalance.objects.create(
                employee=self.employee, leave_type=self.leave_type,
                allocated_days=Decimal('12'), used_days=Decimal('0'), year=2026,
            )


class LeaveRequestModelTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.employee = make_employee('emp002', department=self.dept)
        self.leave_type = make_leave_type()

    def test_create_leave_request_defaults_to_pending(self):
        lr = LeaveRequest.objects.create(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2026, 8, 10), end_date=date(2026, 8, 12), total_days=Decimal('3'),
        )
        self.assertEqual(lr.status, LeaveRequest.Status.PENDING)

    def test_clean_rejects_end_before_start(self):
        lr = LeaveRequest(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2026, 8, 12), end_date=date(2026, 8, 10), total_days=Decimal('1'),
        )
        with self.assertRaises(ValidationError):
            lr.clean()

    def test_str_representation(self):
        lr = LeaveRequest.objects.create(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2026, 8, 10), end_date=date(2026, 8, 12), total_days=Decimal('3'),
        )
        self.assertIn(self.employee.employee_code, str(lr))
        self.assertIn(self.leave_type.code, str(lr))
