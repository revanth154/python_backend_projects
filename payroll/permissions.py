from rest_framework.permissions import BasePermission, SAFE_METHODS


class PayrollPermission(BasePermission):

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        role = request.user.role

        if role in ["ADMIN", "HR"]:
            return True

        if role == "MANAGER":
            return request.method in SAFE_METHODS

        if role == "EMPLOYEE":
            return request.method in SAFE_METHODS

        return False

    def has_object_permission(self, request, view, obj):

        role = request.user.role

        if role in ["ADMIN", "HR"]:
            return True

        return request.method in SAFE_METHODS