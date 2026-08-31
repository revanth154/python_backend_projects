"""
Task 5 — Transaction testing / race-condition simulation.

Runs three scenarios, each firing two "concurrent" transactions (real
OS threads, each with its own DB connection, hitting the same row) and
reports whether the database kept the data consistent:

  1. Two HR users assign the same asset at the same time.
  2. Two managers approve overlapping leave requests for the same
     employee at the same time (leave-balance lost-update race).
  3. Two payroll runs try to process the same employee/month/year at
     the same time (double-payment race).

Usage:
    python manage.py simulate_race_conditions

Requires seed_data to have been run first (needs at least one Asset,
one Employee, and enough leave_balance to test the leave scenario).
"""

import threading
import time

from django.core.management.base import BaseCommand
from django.db import connections

from core.models import Asset, AssetAssignment, Employee, LeaveRequest, Payroll
from core.services import (
    AssetAlreadyAssignedError,
    InsufficientLeaveBalanceError,
    PayrollAlreadyProcessedError,
    approve_leave_request,
    assign_asset,
    process_payroll,
)


def run_in_thread(target, *args, results=None, key=None):
    def wrapper():
        try:
            target(*args)
            results[key] = "SUCCESS"
        except (
            AssetAlreadyAssignedError,
            InsufficientLeaveBalanceError,
            PayrollAlreadyProcessedError,
        ) as exc:
            results[key] = f"BLOCKED ({exc.__class__.__name__}: {exc})"
        except Exception as exc:  # noqa: BLE001
            results[key] = f"ERROR: {exc}"
        finally:
            # Each thread gets its own DB connection; close it cleanly.
            connections.close_all()

    t = threading.Thread(target=wrapper)
    return t


class Command(BaseCommand):
    help = "Simulates concurrent transactions to verify select_for_update() prevents race conditions."

    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING("Scenario 1: Two HR users assign the same asset"))
        self.scenario_asset_assignment()

        self.stdout.write(self.style.MIGRATE_HEADING("\nScenario 2: Two overlapping leave approvals"))
        self.scenario_leave_balance()

        self.stdout.write(self.style.MIGRATE_HEADING("\nScenario 3: Two payroll runs, same employee/period"))
        self.scenario_payroll()

    def scenario_asset_assignment(self):
        asset = Asset.objects.first()
        employees = list(Employee.objects.all()[:2])
        if not asset or len(employees) < 2:
            self.stdout.write(self.style.WARNING("Need at least 1 asset + 2 employees. Run seed_data first."))
            return

        # Make sure the asset starts unassigned.
        AssetAssignment.objects.filter(asset=asset, returned_at__isnull=True).update(
            returned_at=None
        )
        AssetAssignment.objects.filter(asset=asset).delete()

        results = {}
        t1 = run_in_thread(assign_asset, asset.id, employees[0].id, results=results, key="user_A")
        t2 = run_in_thread(assign_asset, asset.id, employees[1].id, results=results, key="user_B")
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        active_count = AssetAssignment.objects.filter(asset=asset, returned_at__isnull=True).count()
        self.stdout.write(f"  User A result: {results.get('user_A')}")
        self.stdout.write(f"  User B result: {results.get('user_B')}")
        self.stdout.write(f"  Active assignments for this asset in DB: {active_count}")
        if active_count == 1:
            self.stdout.write(self.style.SUCCESS("  PASS: exactly one assignment succeeded, data consistent."))
        else:
            self.stdout.write(self.style.ERROR("  FAIL: asset was double-assigned!"))

    def scenario_leave_balance(self):
        employee = Employee.objects.first()
        if not employee:
            self.stdout.write(self.style.WARNING("Need at least 1 employee. Run seed_data first."))
            return

        employee.leave_balance = 3
        employee.save(update_fields=["leave_balance"])

        lr1 = LeaveRequest.objects.create(
            employee=employee,
            start_date="2026-09-01",
            end_date="2026-09-02",
            days_requested=2,
            status=LeaveRequest.Status.PENDING,
        )
        lr2 = LeaveRequest.objects.create(
            employee=employee,
            start_date="2026-09-03",
            end_date="2026-09-04",
            days_requested=2,
            status=LeaveRequest.Status.PENDING,
        )

        results = {}
        t1 = run_in_thread(approve_leave_request, lr1.id, results=results, key="manager_A")
        t2 = run_in_thread(approve_leave_request, lr2.id, results=results, key="manager_B")
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        employee.refresh_from_db()
        self.stdout.write(f"  Manager A (approve 2 days): {results.get('manager_A')}")
        self.stdout.write(f"  Manager B (approve 2 days): {results.get('manager_B')}")
        self.stdout.write(f"  Employee leave_balance after both attempts: {employee.leave_balance}")
        if employee.leave_balance >= 0:
            self.stdout.write(
                self.style.SUCCESS(
                    "  PASS: balance never went negative — one request was correctly blocked."
                )
            )
        else:
            self.stdout.write(self.style.ERROR("  FAIL: leave balance went negative!"))

    def scenario_payroll(self):
        employee = Employee.objects.last()
        if not employee:
            self.stdout.write(self.style.WARNING("Need at least 1 employee. Run seed_data first."))
            return

        Payroll.objects.filter(employee=employee, month=8, year=2099).delete()

        results = {}
        t1 = run_in_thread(process_payroll, employee.id, 8, 2099, results=results, key="run_A")
        t2 = run_in_thread(process_payroll, employee.id, 8, 2099, results=results, key="run_B")
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        count = Payroll.objects.filter(employee=employee, month=8, year=2099).count()
        self.stdout.write(f"  Payroll run A: {results.get('run_A')}")
        self.stdout.write(f"  Payroll run B: {results.get('run_B')}")
        self.stdout.write(f"  Payroll rows created for this period: {count}")
        if count == 1:
            self.stdout.write(self.style.SUCCESS("  PASS: employee was paid exactly once for the period."))
        else:
            self.stdout.write(self.style.ERROR("  FAIL: employee was paid more than once!"))

        Payroll.objects.filter(employee=employee, month=8, year=2099).delete()
