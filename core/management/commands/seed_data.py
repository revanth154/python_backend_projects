"""
Populates the database with enough rows that PostgreSQL's planner
actually prefers index scans over sequential scans, so Task 3's
EXPLAIN ANALYZE output is meaningful.

Usage:
    python manage.py seed_data --employees 500 --days 180
"""

import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import (
    Asset,
    Attendance,
    Department,
    Employee,
    LeaveRequest,
    Payroll,
)


class Command(BaseCommand):
    help = "Seed the database with sample HR data for realistic EXPLAIN ANALYZE plans."

    def add_arguments(self, parser):
        parser.add_argument("--employees", type=int, default=500)
        parser.add_argument("--days", type=int, default=180)

    def handle(self, *args, **options):
        n_employees = options["employees"]
        n_days = options["days"]

        with transaction.atomic():
            departments = [
                Department.objects.get_or_create(name=name)[0]
                for name in ["Engineering", "Sales", "HR", "Finance", "Operations"]
            ]

            employees = []
            for i in range(n_employees):
                dept = random.choice(departments)
                emp, created = Employee.objects.get_or_create(
                    email=f"employee{i}@example.com",
                    defaults=dict(
                        first_name=f"First{i}",
                        last_name=f"Last{i}",
                        department=dept,
                        salary=Decimal(random.randint(30000, 150000)),
                        leave_balance=Decimal(random.randint(0, 20)),
                        date_joined=date(2020, 1, 1) + timedelta(days=random.randint(0, 1500)),
                    ),
                )
                employees.append(emp)

            self.stdout.write(f"Employees ready: {len(employees)}")

            statuses = [
                Attendance.Status.PRESENT,
                Attendance.Status.PRESENT,
                Attendance.Status.PRESENT,
                Attendance.Status.ABSENT,
                Attendance.Status.HALF_DAY,
                Attendance.Status.ON_LEAVE,
            ]

            start_date = date.today() - timedelta(days=n_days)
            batch = []
            for emp in employees:
                for d in range(n_days):
                    att_date = start_date + timedelta(days=d)
                    batch.append(
                        Attendance(
                            employee=emp,
                            attendance_date=att_date,
                            status=random.choice(statuses),
                        )
                    )
                if len(batch) > 5000:
                    Attendance.objects.bulk_create(batch, ignore_conflicts=True)
                    batch = []
            if batch:
                Attendance.objects.bulk_create(batch, ignore_conflicts=True)

            self.stdout.write("Attendance seeded.")

            payroll_batch = []
            for emp in employees:
                for m in range(1, 9):  # Jan-Aug 2026
                    net = emp.salary / 12
                    payroll_batch.append(
                        Payroll(
                            employee=emp,
                            month=m,
                            year=2026,
                            base_amount=net,
                            bonus=Decimal("0"),
                            deductions=Decimal("0"),
                            net_amount=net,
                            is_processed=(m < 8),
                        )
                    )
            Payroll.objects.bulk_create(payroll_batch, ignore_conflicts=True)
            self.stdout.write("Payroll seeded.")

            leave_batch = []
            for emp in random.sample(employees, min(len(employees), n_employees // 3)):
                start = date(2026, 8, random.randint(1, 20))
                leave_batch.append(
                    LeaveRequest(
                        employee=emp,
                        start_date=start,
                        end_date=start + timedelta(days=random.randint(0, 4)),
                        days_requested=Decimal(random.randint(1, 5)),
                        status=random.choice(
                            [LeaveRequest.Status.PENDING, LeaveRequest.Status.APPROVED]
                        ),
                    )
                )
            LeaveRequest.objects.bulk_create(leave_batch, ignore_conflicts=True)
            self.stdout.write("Leave requests seeded.")

            for i in range(20):
                Asset.objects.get_or_create(
                    asset_tag=f"AST-{i:04d}",
                    defaults=dict(name=f"Laptop {i}", category="Laptop"),
                )
            self.stdout.write("Assets seeded.")

        self.stdout.write(self.style.SUCCESS("Seeding complete. Run: ANALYZE; in psql, then explain_queries."))
