from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'admin')


class IsHR(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ('admin', 'hr'))


class IsManager(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ('admin', 'hr', 'manager'))


class IsAdminOrHR(BasePermission):
    """Full access for admin/hr, read-only for everyone else authenticated."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in ('admin', 'hr')


class IsOwnerOrAdminHR(BasePermission):
    """Object-level permission: owner of the record, or admin/hr, may access."""

    def has_object_permission(self, request, view, obj):
        if request.user.role in ('admin', 'hr'):
            return True
        owner_user = getattr(getattr(obj, 'employee', None), 'user', None)
        return owner_user == request.user


class IsManagerOfEmployee(BasePermission):
    """Allows a manager to act only on their department's leave requests."""

    def has_object_permission(self, request, view, obj):
        if request.user.role in ('admin', 'hr'):
            return True
        if request.user.role == 'manager':
            employee = getattr(request.user, 'employee_profile', None)
            return employee and obj.employee.department_id == employee.department_id
        return False
