"""
performance/tests/factories.py

Lightweight object builders used across the test suite. Uses the
`employees` app's Employee/Department models bundled alongside this
project for a runnable, self-contained test setup.
"""
import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model

from employees.models import Department, Employee
from performance.models import Goal, PerformanceCycle, PerformanceReview

User = get_user_model()

_counter = {"n": 0}


def _next():
    _counter["n"] += 1
    return _counter["n"]


def make_department(**kwargs):
    n = _next()
    defaults = {"name": f"Department {n}"}
    defaults.update(kwargs)
    return Department.objects.create(**defaults)


def make_employee(**kwargs):
    n = _next()
    user = User.objects.create_user(username=f"user{n}", password="pass1234")
    defaults = {
        "user": user,
        "name": f"Employee {n}",
        "department": kwargs.pop("department", None) or make_department(),
        "role": "employee",
    }
    defaults.update(kwargs)
    return Employee.objects.create(**defaults)


def make_manager_and_report():
    manager = make_employee(role="manager")
    report = make_employee(manager=manager)
    return manager, report


def make_cycle(**kwargs):
    n = _next()
    defaults = {
        "cycle_name": f"Cycle {n}",
        "start_date": datetime.date(2026, 1, 1),
        "end_date": datetime.date(2026, 12, 31),
        "status": PerformanceCycle.Status.DRAFT,
    }
    defaults.update(kwargs)
    return PerformanceCycle.objects.create(**defaults)


def make_goal(**kwargs):
    n = _next()
    defaults = {
        "title": f"Goal {n}",
        "goal_type": Goal.GoalType.KPI,
        "weightage": Decimal("50.00"),
        "target_value": Decimal("100"),
        "achieved_value": Decimal("0"),
        "status": Goal.Status.NOT_STARTED,
    }
    defaults.update(kwargs)
    return Goal.objects.create(**defaults)


def make_review(**kwargs):
    defaults = {}
    defaults.update(kwargs)
    return PerformanceReview.objects.create(**defaults)
