import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from employees.models import (
    Attendance,
    BankDetail,
    Department,
    Designation,
    Employee,
    LeavePolicy,
    LeaveRequest,
    Payroll,
    PerformanceReview,
)


class Command(BaseCommand):
    help = "Seed the database with demo HR data for cache benchmarking."

    def add_arguments(self, parser):
        parser.add_argument("--employees", type=int, default=200)

    def handle(self, *args, **options):
        n_employees = options["employees"]

        dept_names = ["Engineering", "HR", "Finance", "Sales", "Marketing", "Operations", "Support"]
        departments = [Department.objects.get_or_create(name=n, code=n[:3].upper())[0] for n in dept_names]

        desig_titles = [
            ("Intern", 1),
            ("Associate", 2),
            ("Senior Associate", 3),
            ("Manager", 4),
            ("Senior Manager", 5),
            ("Director", 6),
        ]
        designations = [Designation.objects.get_or_create(title=t, defaults={"level": lvl})[0] for t, lvl in desig_titles]

        LeavePolicy.objects.get_or_create(
            name="Standard Policy 2026",
            defaults={"annual_leave_days": 18, "sick_leave_days": 10, "effective_from": date(2026, 1, 1)},
        )

        created = 0
        for i in range(n_employees):
            emp, was_created = Employee.objects.get_or_create(
                first_name=f"Employee{i}",
                last_name="Demo",
                defaults={
                    "department": random.choice(departments),
                    "designation": random.choice(designations),
                    "date_joined": date(2020, 1, 1) + timedelta(days=random.randint(0, 2000)),
                    "is_active": random.random() > 0.05,
                },
            )
            if not was_created:
                continue
            created += 1

            Payroll.objects.get_or_create(
                employee=emp, defaults={"monthly_salary": random.randint(30000, 250000)}
            )
            BankDetail.objects.get_or_create(
                employee=emp,
                defaults={"account_number": f"ACC{1000000 + i}", "ifsc": "HDFC0001234"},
            )

            for d in range(10):
                Attendance.objects.get_or_create(
                    employee=emp,
                    date=date(2026, 8, 1) + timedelta(days=d),
                    defaults={"status": random.choice(["present", "present", "present", "absent", "leave"])},
                )

            PerformanceReview.objects.get_or_create(
                employee=emp, cycle="2026-H1", defaults={"rating": round(random.uniform(2.5, 5.0), 1)}
            )

            if random.random() > 0.7:
                LeaveRequest.objects.create(
                    employee=emp,
                    start_date=date(2026, 9, 10),
                    end_date=date(2026, 9, 12),
                    status=random.choice(["pending", "approved", "rejected"]),
                )

        self.stdout.write(self.style.SUCCESS(f"Seeded {created} new employees (requested {n_employees})."))
