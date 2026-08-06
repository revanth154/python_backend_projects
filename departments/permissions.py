from rest_framework.permissions import BasePermission, SAFE_METHODS


class DepartmentPermission(BasePermission):
    """
    Enterprise RBAC for Department Module
    """

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        role = request.user.role

        # Full Access
        if role in ["ADMIN", "HR"]:
            return True

        # Read Only
        if role in ["MANAGER", "EMPLOYEE"]:
            return request.method in SAFE_METHODS

        return False

    def has_object_permission(self, request, view, obj):

        role = request.user.role

        if role in ["ADMIN", "HR"]:
            return True

        if role in ["MANAGER", "EMPLOYEE"]:
            return request.method in SAFE_METHODS
