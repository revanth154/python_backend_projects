"""Shared helpers for building test fixtures quickly and consistently."""
from datetime import date

from django.contrib.auth.models import User

from accounts.models import Department, Employee
from leave_management.models import LeaveType


def make_department(name='Engineering', code='ENG'):
    return Department.objects.create(name=name, code=code)


def make_user(username, first_name='Test', last_name='User', password='pass1234'):
    return User.objects.create_user(
        username=username, password=password, first_name=first_name, last_name=last_name,
        email=f'{username}@example.com',
    )


def make_employee(username, role=Employee.Role.EMPLOYEE, department=None, manager=None, code=None):
    user = make_user(username)
    return Employee.objects.create(
        user=user,
        employee_code=code or username.upper(),
        department=department,
        manager=manager,
        role=role,
        date_joined=date(2022, 1, 1),
    )


def make_leave_type(name='Casual Leave', code='CL', quota=12, is_paid=True):
    return LeaveType.objects.create(name=name, code=code, annual_quota=quota, is_paid=is_paid)


def future_weekday(days_ahead, weekday=0):
    """
    Return a future date at least `days_ahead` away that falls on `weekday`
    (0=Monday ... 4=Friday), so date-range tests never accidentally land on
    a weekend and produce zero working days.
    """
    from datetime import timedelta
    candidate = date.today() + timedelta(days=days_ahead)
    offset = (weekday - candidate.weekday()) % 7
    return candidate + timedelta(days=offset)
