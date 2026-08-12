"""
performance/permissions.py

Role-based permissions.

Assumes the authenticated user is linked to an Employee record via
`request.user.employee` (adjust `get_employee` if your project differs),
and that the Employee/User model exposes boolean-ish role helpers or a
`role` field with values like "employee", "manager", "hr", "admin".
Adjust the role-detection helpers below to match your actual user model.
"""
from rest_framework import permissions


def get_employee(request):
    """Return the Employee instance linked to the requesting user, or None."""
    return getattr(request.user, "employee", None)


def is_hr(request):
    employee = get_employee(request)
    return bool(
        request.user.is_staff
        or getattr(employee, "role", "") == "hr"
        or request.user.groups.filter(name="HR").exists()
    )


def is_admin(request):
    return bool(request.user.is_superuser or request.user.is_staff)


def is_manager_of(request, employee):
    """True if request.user manages the given employee."""
    requester = get_employee(request)
    if not requester or not employee:
        return False
    return getattr(employee, "manager_id", None) == requester.id


class IsHRUser(permissions.BasePermission):
    """Rule: HR performs final approval; HR can manage cycles."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (is_hr(request) or is_admin(request)))


class IsAdminUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_admin(request))


class IsSelfOrManagerOrHR(permissions.BasePermission):
    """
    Rule: Employees can edit only their own self-review.
    Rule: Managers review only their direct team.
    Rule: HR performs final approval (read/write on everything).
    """

    def has_object_permission(self, request, view, obj):
        if is_hr(request) or is_admin(request):
            return True

        employee = get_employee(request)
        if employee is None:
            return False

        # Self access
        if obj.employee_id == employee.id:
            return request.method in permissions.SAFE_METHODS or view.action in (
                "submit_self",
                "update_self",
                "retrieve",
                "list",
            )

        # Manager access to direct reports only
        if is_manager_of(request, obj.employee):
            return True

        return False


class IsGoalOwnerManagerOrHR(permissions.BasePermission):
    """Goal CRUD: owner (read), manager of owner, or HR/Admin (full)."""

    def has_object_permission(self, request, view, obj):
        if is_hr(request) or is_admin(request):
            return True
        employee = get_employee(request)
        if employee is None:
            return False
        if obj.employee_id == employee.id:
            return request.method in permissions.SAFE_METHODS
        if is_manager_of(request, obj.employee):
            return True
        return False
