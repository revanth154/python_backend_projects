"""
Role-based permissions used by the API views. Relies on request.user having
a related `employee_profile` (see accounts.Employee).
"""
from rest_framework.permissions import BasePermission


def get_employee(request):
    return getattr(request.user, 'employee_profile', None)


class IsEmployee(BasePermission):
    """Any authenticated user with an employee profile."""

    message = 'You must be a registered employee to perform this action.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and get_employee(request))


class IsManager(BasePermission):
    message = 'Only managers can perform this action.'

    def has_permission(self, request, view):
        employee = get_employee(request)
        return bool(employee and (employee.is_manager or employee.is_hr or employee.is_admin))


class IsHR(BasePermission):
    message = 'Only HR can perform this action.'

    def has_permission(self, request, view):
        employee = get_employee(request)
        return bool(employee and (employee.is_hr or employee.is_admin))


class IsAdmin(BasePermission):
    message = 'Only Admin can perform this action.'

    def has_permission(self, request, view):
        employee = get_employee(request)
        return bool(employee and employee.is_admin)


class IsOwnerEmployee(BasePermission):
    """Object-level: the leave request belongs to the requesting employee."""

    message = 'You can only access your own leave requests.'

    def has_object_permission(self, request, view, obj):
        employee = get_employee(request)
        return bool(employee and obj.employee_id == employee.id)


class IsManagerOfEmployee(BasePermission):
    """Object-level: the requesting manager manages the leave request's employee."""

    message = "You can only act on your team's leave requests."

    def has_object_permission(self, request, view, obj):
        employee = get_employee(request)
        if not employee:
            return False
        if employee.is_hr or employee.is_admin:
            return True
        return obj.employee.manager_id == employee.id
