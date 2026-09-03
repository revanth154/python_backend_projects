"""
Regression tests: every Task 1 / Task 2 queryset must issue a FIXED, small
number of queries regardless of how many Employee rows exist.

Run with:
    python manage.py test hrms.tests.test_query_counts

These use Django's `assertNumQueries` context manager, which fails loudly
the moment someone accidentally reintroduces an N+1 (e.g. by removing
select_related, or by accessing a related object in a serializer without
prefetch_related).
"""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase

from hrms.models import (
    Department, Employee, Attendance, Leave, Payroll, Performance,
    Project, Task,
)
from hrms import queries_task1 as q1
from hrms.queries_task2 import employee_analytics_queryset

User = get_user_model()


def _make_employee(code, dept, username):
    user = User.objects.create_user(username=username, password="x")
    return Employee.objects.create(
        user=user, employee_code=code, department=dept,
        designation="Engineer", date_joined=date(2024, 1, 1),
    )


class QueryCountTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        dept = Department.objects.create(name="Engineering", code="ENG")
        cls.dept = dept
        cls.employees = [
            _make_employee(f"EMP{i:03d}", dept, f"user{i}") for i in range(25)
        ]

        today = date.today()
        project = Project.objects.create(name="Platform Revamp", status="active", department=dept)

        for i, emp in enumerate(cls.employees):
            # Attendance for some employees only, to exercise "no attendance" branch.
            if i % 3 != 0:
                for d in range(5):
                    Attendance.objects.create(
                        employee=emp, date=today - timedelta(days=d), status="present"
                    )
            # Pending leave for some.
            if i % 4 == 0:
                Leave.objects.create(
                    employee=emp, leave_type="casual",
                    start_date=today, end_date=today + timedelta(days=1),
                    status="pending",
                )
            # Payroll history.
            Payroll.objects.create(
                employee=emp, month=today.replace(day=1),
                basic=50000, allowances=5000, deductions=2000, net_salary=53000,
            )
            # Performance review.
            Performance.objects.create(
                employee=emp, review_period="2026-Q2", rating=4.0, reviewed_on=today,
            )
            # Overdue task for some.
            if i % 5 == 0:
                Task.objects.create(
                    project=project, assigned_to=emp, title=f"Task {i}",
                    status="todo", due_date=today - timedelta(days=2),
                )

    def test_no_attendance_is_constant_queries(self):
        with self.assertNumQueries(1):
            list(q1.employees_with_no_attendance())

    def test_pending_leave_is_constant_queries(self):
        with self.assertNumQueries(1):
            list(q1.employees_with_pending_leave())

    def test_latest_salary_is_constant_queries(self):
        with self.assertNumQueries(1):
            list(q1.employees_with_latest_salary())

    def test_latest_performance_is_constant_queries(self):
        with self.assertNumQueries(1):
            list(q1.employees_with_latest_performance_rating_v2())

    def test_overdue_tasks_is_constant_queries(self):
        with self.assertNumQueries(1):
            list(q1.employees_with_overdue_tasks())

    def test_task2_analytics_is_single_query(self):
        with self.assertNumQueries(1):
            list(employee_analytics_queryset())

    def test_task2_result_shape(self):
        rows = list(employee_analytics_queryset())
        self.assertEqual(len(rows), len(self.employees))
        row = rows[0]
        for key in (
            "employee_code", "department__name", "current_salary",
            "attendance_percentage", "leave_count", "performance_rating",
            "active_projects",
        ):
            self.assertIn(key, row)
