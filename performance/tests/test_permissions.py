from decimal import Decimal

from django.test import RequestFactory, TestCase

from employees.models import Employee
from performance.permissions import (
    IsGoalOwnerManagerOrHR,
    IsHRUser,
    is_hr,
    is_manager_of,
)
from .factories import make_cycle, make_employee, make_goal


class RoleDetectionTests(TestCase):
    def test_is_hr_true_for_hr_role(self):
        hr = make_employee(role=Employee.Role.HR)
        request = RequestFactory().get("/")
        request.user = hr.user
        self.assertTrue(is_hr(request))

    def test_is_hr_false_for_employee(self):
        emp = make_employee(role=Employee.Role.EMPLOYEE)
        request = RequestFactory().get("/")
        request.user = emp.user
        self.assertFalse(is_hr(request))

    def test_is_manager_of_direct_report(self):
        manager = make_employee(role=Employee.Role.MANAGER)
        report = make_employee(manager=manager)
        request = RequestFactory().get("/")
        request.user = manager.user
        self.assertTrue(is_manager_of(request, report))

    def test_is_manager_of_non_report(self):
        manager = make_employee(role=Employee.Role.MANAGER)
        stranger = make_employee()
        request = RequestFactory().get("/")
        request.user = manager.user
        self.assertFalse(is_manager_of(request, stranger))


class IsHRUserPermissionTests(TestCase):
    def test_hr_user_has_permission(self):
        hr = make_employee(role=Employee.Role.HR)
        request = RequestFactory().get("/")
        request.user = hr.user
        self.assertTrue(IsHRUser().has_permission(request, None))

    def test_regular_employee_denied(self):
        emp = make_employee(role=Employee.Role.EMPLOYEE)
        request = RequestFactory().get("/")
        request.user = emp.user
        self.assertFalse(IsHRUser().has_permission(request, None))


class GoalPermissionTests(TestCase):
    def test_owner_can_read_own_goal(self):
        employee = make_employee()
        cycle = make_cycle()
        goal = make_goal(employee=employee, performance_cycle=cycle)
        request = RequestFactory().get("/")
        request.user = employee.user
        self.assertTrue(
            IsGoalOwnerManagerOrHR().has_object_permission(request, None, goal)
        )

    def test_owner_cannot_write_own_goal(self):
        employee = make_employee()
        cycle = make_cycle()
        goal = make_goal(employee=employee, performance_cycle=cycle)
        request = RequestFactory().post("/")
        request.user = employee.user
        self.assertFalse(
            IsGoalOwnerManagerOrHR().has_object_permission(request, None, goal)
        )

    def test_manager_can_access_report_goal(self):
        manager = make_employee(role=Employee.Role.MANAGER)
        report = make_employee(manager=manager)
        cycle = make_cycle()
        goal = make_goal(employee=report, performance_cycle=cycle)
        request = RequestFactory().post("/")
        request.user = manager.user
        self.assertTrue(
            IsGoalOwnerManagerOrHR().has_object_permission(request, None, goal)
        )

    def test_unrelated_employee_denied(self):
        employee = make_employee()
        stranger = make_employee()
        cycle = make_cycle()
        goal = make_goal(employee=employee, performance_cycle=cycle)
        request = RequestFactory().get("/")
        request.user = stranger.user
        self.assertFalse(
            IsGoalOwnerManagerOrHR().has_object_permission(request, None, goal)
        )
