"""
Task 5 automated tests.

- TestAssetAssignmentRace / TestLeaveBalanceRace: spin up two real
  threads (separate DB connections) racing on the same row and assert
  only one succeeds — this is the automated version of
  `manage.py simulate_race_conditions`.
- TestTransactionRollback: proves that a failure partway through a
  multi-step atomic() block rolls back *all* of it, leaving no partial
  writes (e.g. an employee record was NOT created if a later step in
  the same transaction fails).

Run with:  python manage.py test tests
(requires a real PostgreSQL test database — TransactionTestCase spins
up real, separate connections per thread, which SQLite's default
in-memory mode does not support well, so this must run on PostgreSQL.)
"""

import threading
from datetime import date
from decimal import Decimal

from django.db import IntegrityError, connections, transaction
from django.test import TransactionTestCase

from core.models import Asset, AssetAssignment, Department, Employee, LeaveRequest, Payroll
from core.services import (
    AssetAlreadyAssignedError,
    approve_leave_request,
    assign_asset,
    process_payroll,
)


def make_employee(dept, email, salary="50000", leave_balance="10"):
    return Employee.objects.create(
        first_name="Test",
        last_name="User",
        email=email,
        department=dept,
        salary=Decimal(salary),
        leave_balance=Decimal(leave_balance),
        date_joined=date(2024, 1, 1),
    )


class TestAssetAssignmentRace(TransactionTestCase):
    """Example Problem: two HR users assign the same asset simultaneously."""

    def setUp(self):
        self.dept = Department.objects.create(name="Engineering")
        self.emp_a = make_employee(self.dept, "a@example.com")
        self.emp_b = make_employee(self.dept, "b@example.com")
        self.asset = Asset.objects.create(asset_tag="AST-0001", name="Laptop")

    def test_only_one_assignment_wins(self):
        results = {}

        def worker(employee_id, key):
            try:
                assign_asset(self.asset.id, employee_id)
                results[key] = "success"
            except AssetAlreadyAssignedError:
                results[key] = "blocked"
            finally:
                connections.close_all()

        t1 = threading.Thread(target=worker, args=(self.emp_a.id, "a"))
        t2 = threading.Thread(target=worker, args=(self.emp_b.id, "b"))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        outcomes = sorted(results.values())
        self.assertEqual(outcomes, ["blocked", "success"])
        self.assertEqual(
            AssetAssignment.objects.filter(asset=self.asset, returned_at__isnull=True).count(),
            1,
        )


class TestLeaveBalanceRace(TransactionTestCase):
    def setUp(self):
        self.dept = Department.objects.create(name="Sales")
        self.emp = make_employee(self.dept, "c@example.com", leave_balance="3")
        self.lr1 = LeaveRequest.objects.create(
            employee=self.emp,
            start_date="2026-09-01",
            end_date="2026-09-02",
            days_requested=2,
            status=LeaveRequest.Status.PENDING,
        )
        self.lr2 = LeaveRequest.objects.create(
            employee=self.emp,
            start_date="2026-09-03",
            end_date="2026-09-04",
            days_requested=2,
            status=LeaveRequest.Status.PENDING,
        )

    def test_balance_never_goes_negative(self):
        results = {}

        def worker(lr_id, key):
            try:
                approve_leave_request(lr_id)
                results[key] = "success"
            except Exception:  # noqa: BLE001
                results[key] = "blocked"
            finally:
                connections.close_all()

        t1 = threading.Thread(target=worker, args=(self.lr1.id, "a"))
        t2 = threading.Thread(target=worker, args=(self.lr2.id, "b"))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        self.emp.refresh_from_db()
        self.assertGreaterEqual(self.emp.leave_balance, 0)
        # Only one of the two 2-day requests can fit in a 3-day balance.
        self.assertEqual(sorted(results.values()), ["blocked", "success"])


class TestPayrollDoubleProcessingRace(TransactionTestCase):
    def setUp(self):
        self.dept = Department.objects.create(name="Finance")
        self.emp = make_employee(self.dept, "d@example.com")

    def test_only_one_payroll_row_created(self):
        results = {}

        def worker(key):
            try:
                process_payroll(self.emp.id, 8, 2099)
                results[key] = "success"
            except Exception:  # noqa: BLE001
                results[key] = "blocked"
            finally:
                connections.close_all()

        t1 = threading.Thread(target=worker, args=("a",))
        t2 = threading.Thread(target=worker, args=("b",))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        self.assertEqual(
            Payroll.objects.filter(employee=self.emp, month=8, year=2099).count(), 1
        )
        self.assertEqual(sorted(results.values()), ["blocked", "success"])


class TestTransactionRollback(TransactionTestCase):
    """
    Verifies that when a step inside an atomic() block fails, every
    earlier write in that same block is rolled back — no partial state.
    """

    def setUp(self):
        self.dept = Department.objects.create(name="Ops")

    def test_failed_step_rolls_back_earlier_writes_in_same_block(self):
        email = "rollback-test@example.com"

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                # Step 1: succeeds on its own.
                Employee.objects.create(
                    first_name="Rollback",
                    last_name="Test",
                    email=email,
                    department=self.dept,
                    salary=Decimal("40000"),
                    date_joined=date(2024, 1, 1),
                )
                # Step 2: violates the salary >= 0 check constraint,
                # forcing the whole atomic block to roll back, including
                # step 1's otherwise-valid insert.
                Employee.objects.create(
                    first_name="Rollback",
                    last_name="Test2",
                    email="rollback-test-2@example.com",
                    department=self.dept,
                    salary=Decimal("-500"),
                    date_joined=date(2024, 1, 1),
                )

        self.assertFalse(Employee.objects.filter(email=email).exists())
        self.assertFalse(
            Employee.objects.filter(email="rollback-test-2@example.com").exists()
        )

    def test_check_constraint_blocks_invalid_leave_dates(self):
        emp = make_employee(self.dept, "e@example.com")
        with self.assertRaises(IntegrityError):
            LeaveRequest.objects.create(
                employee=emp,
                start_date="2026-09-10",
                end_date="2026-09-05",  # before start_date -> violates check
                days_requested=1,
            )

    def test_unique_constraint_blocks_duplicate_attendance(self):
        from core.models import Attendance

        emp = make_employee(self.dept, "f@example.com")
        Attendance.objects.create(
            employee=emp, attendance_date="2026-08-20", status=Attendance.Status.PRESENT
        )
        with self.assertRaises(IntegrityError):
            Attendance.objects.create(
                employee=emp,
                attendance_date="2026-08-20",
                status=Attendance.Status.ABSENT,
            )
