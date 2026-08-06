from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from leave_management.models import LeaveBalance, LeaveRequest
from leave_management.services import LeaveService
from .factories import make_department, make_employee, make_leave_type


class CalculateLeaveDaysTests(TestCase):
    def test_simple_range_excludes_weekends_by_default(self):
        # Mon 2026-08-10 to Fri 2026-08-14 = 5 working days, no weekend in range
        days = LeaveService.calculate_leave_days(date(2026, 8, 10), date(2026, 8, 14))
        self.assertEqual(days, 5)

    def test_range_spanning_weekend_excludes_sat_sun(self):
        # Fri 2026-08-14 to Mon 2026-08-17 -> Fri, Mon count; Sat/Sun excluded = 2 days
        days = LeaveService.calculate_leave_days(date(2026, 8, 14), date(2026, 8, 17))
        self.assertEqual(days, 2)

    def test_single_day_leave(self):
        days = LeaveService.calculate_leave_days(date(2026, 8, 10), date(2026, 8, 10))
        self.assertEqual(days, 1)

    def test_end_before_start_raises(self):
        with self.assertRaises(ValidationError):
            LeaveService.calculate_leave_days(date(2026, 8, 10), date(2026, 8, 9))


class LeaveServiceApplyTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.manager = make_employee('mgr001', role='MANAGER', department=self.dept)
        self.employee = make_employee('emp010', department=self.dept, manager=self.manager)
        self.leave_type = make_leave_type(code='CL', quota=12)

    def test_apply_leave_creates_pending_request(self):
        lr = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2026, 8, 10), end_date=date(2026, 8, 11), reason='Personal',
        )
        self.assertEqual(lr.status, LeaveRequest.Status.PENDING)
        self.assertEqual(lr.total_days, 2)

    def test_apply_leave_rejects_past_start_date(self):
        with self.assertRaises(ValidationError):
            LeaveService.apply_leave(
                employee=self.employee, leave_type=self.leave_type,
                start_date=date(2020, 1, 1), end_date=date(2020, 1, 2),
            )

    def test_apply_leave_hr_override_allows_past_date(self):
        lr = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2020, 1, 1), end_date=date(2020, 1, 2), is_hr_override=True,
        )
        self.assertIsNotNone(lr.id)

    def test_apply_leave_rejects_overlap(self):
        LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2026, 8, 10), end_date=date(2026, 8, 12),
        )
        with self.assertRaises(ValidationError):
            LeaveService.apply_leave(
                employee=self.employee, leave_type=self.leave_type,
                start_date=date(2026, 8, 11), end_date=date(2026, 8, 13),
            )

    def test_apply_leave_rejects_insufficient_balance(self):
        small_type = make_leave_type(name='WFH', code='WFH', quota=2)
        with self.assertRaises(ValidationError):
            LeaveService.apply_leave(
                employee=self.employee, leave_type=small_type,
                start_date=date(2026, 8, 10), end_date=date(2026, 8, 14),  # 5 working days > quota 2
            )


class LeaveServiceApprovalWorkflowTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.manager = make_employee('mgr002', role='MANAGER', department=self.dept)
        self.hr = make_employee('hr001', role='HR', department=self.dept)
        self.employee = make_employee('emp020', department=self.dept, manager=self.manager)
        self.leave_type = make_leave_type(code='EL', quota=15)
        self.leave_request = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=date(2026, 9, 7), end_date=date(2026, 9, 9),
        )

    def test_manager_approval_moves_to_manager_approved(self):
        lr = LeaveService.approve_leave(self.leave_request, approver=self.manager, level='MANAGER')
        self.assertEqual(lr.status, LeaveRequest.Status.MANAGER_APPROVED)

    def test_hr_final_approval_deducts_balance(self):
        LeaveService.approve_leave(self.leave_request, approver=self.manager, level='MANAGER')
        lr = LeaveService.approve_leave(self.leave_request, approver=self.hr, level='HR')
        self.assertEqual(lr.status, LeaveRequest.Status.APPROVED)

        balance = LeaveBalance.objects.get(
            employee=self.employee, leave_type=self.leave_type, year=2026
        )
        self.assertEqual(balance.used_days, Decimal('3'))
        self.assertEqual(balance.remaining_days, Decimal('12'))

    def test_reject_leave_sets_rejected_status(self):
        lr = LeaveService.reject_leave(
            self.leave_request, rejected_by=self.manager, level='MANAGER', comments='Not enough staff'
        )
        self.assertEqual(lr.status, LeaveRequest.Status.REJECTED)

    def test_cannot_approve_already_rejected_request(self):
        LeaveService.reject_leave(self.leave_request, rejected_by=self.manager, level='MANAGER')
        with self.assertRaises(ValidationError):
            LeaveService.approve_leave(self.leave_request, approver=self.manager, level='MANAGER')

    def test_cancel_before_approval_does_not_touch_balance(self):
        balance_before = LeaveService.get_or_create_balance(self.employee, self.leave_type, 2026)
        LeaveService.cancel_leave(self.leave_request, cancelled_by=self.employee)
        balance_after = LeaveBalance.objects.get(pk=balance_before.pk)
        self.assertEqual(balance_after.used_days, Decimal('0'))

    def test_cancel_after_full_approval_restores_balance(self):
        LeaveService.approve_leave(self.leave_request, approver=self.manager, level='MANAGER')
        LeaveService.approve_leave(self.leave_request, approver=self.hr, level='HR')
        LeaveService.cancel_leave(self.leave_request, cancelled_by=self.employee)

        balance = LeaveBalance.objects.get(employee=self.employee, leave_type=self.leave_type, year=2026)
        self.assertEqual(balance.used_days, Decimal('0'))
        self.assertEqual(balance.remaining_days, Decimal('15'))

    def test_cannot_cancel_twice(self):
        LeaveService.cancel_leave(self.leave_request, cancelled_by=self.employee)
        with self.assertRaises(ValidationError):
            LeaveService.cancel_leave(self.leave_request, cancelled_by=self.employee)


class EmployeeLeaveSummaryTests(TestCase):
    def setUp(self):
        self.dept = make_department()
        self.employee = make_employee('emp030', department=self.dept)
        self.leave_type = make_leave_type(code='SL', quota=10)
        LeaveService.get_or_create_balance(self.employee, self.leave_type, 2026)

    def test_summary_reflects_balance(self):
        summary = LeaveService.employee_leave_summary(self.employee, year=2026)
        self.assertEqual(len(summary), 1)
        self.assertEqual(summary[0]['leave_type'], 'SL')
        self.assertEqual(summary[0]['allocated_days'], Decimal('10'))
