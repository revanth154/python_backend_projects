"""
Lightweight helper factories for building test data consistently
across the whole suite (used instead of a full factory_boy dependency
to keep the project dependency-light).
"""
from datetime import date

from django.contrib.auth import get_user_model

from employees.models import Department, Employee

User = get_user_model()

_counter = {"dept": 0, "emp": 0, "user": 0}


def make_department(**kwargs):
    _counter["dept"] += 1
    defaults = {
        "name": f"Department {_counter['dept']}",
        "code": f"D{_counter['dept']:03d}",
    }
    defaults.update(kwargs)
    return Department.objects.create(**defaults)


def make_user(role=User.Role.EMPLOYEE, **kwargs):
    _counter["user"] += 1
    defaults = {
        "username": f"user{_counter['user']}",
        "email": f"user{_counter['user']}@example.com",
        "password": "StrongPass123!",
        "role": role,
    }
    defaults.update(kwargs)
    password = defaults.pop("password")
    user = User.objects.create_user(password=password, **defaults)
    return user


def make_employee(department=None, user=None, **kwargs):
    _counter["emp"] += 1
    department = department or make_department()
    defaults = {
        "employee_id": f"EMP{_counter['emp']:04d}",
        "first_name": "Test",
        "last_name": f"Employee{_counter['emp']}",
        "email": f"employee{_counter['emp']}@example.com",
        "department": department,
        "salary": 50000,
        "joining_date": date(2023, 1, 1),
        "user": user,
    }
    defaults.update(kwargs)
    return Employee.objects.create(**defaults)
