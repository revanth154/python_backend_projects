from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """
    Only Admin can perform all operations.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "ADMIN"
        )


class IsHR(BasePermission):
    """
    HR can manage employees.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "HR"
        )


class IsManager(BasePermission):
    """
    Manager can only view employees.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "MANAGER"
        )


class IsEmployee(BasePermission):
    """
    Employee can only view their own profile.
    """

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return obj.email == request.user.email


class EmployeePermission(BasePermission):
    """
    Enterprise RBAC Permission
    """

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        role = request.user.role

        # Admin → Full Access
        if role == "ADMIN":
            return True

        # HR → Full Employee Management
        if role == "HR":
            return True

        # Manager → Read Only
        if role == "MANAGER":
            return request.method in SAFE_METHODS

        # Employee → Read Only
        if role == "EMPLOYEE":
            return request.method in SAFE_METHODS

        return False

    def has_object_permission(self, request, view, obj):

        role = request.user.role

        if role in ["ADMIN", "HR"]:
            return True

        if role == "MANAGER":
            return request.method in SAFE_METHODS

        if role == "EMPLOYEE":
            return obj.email == request.user.email

        return False