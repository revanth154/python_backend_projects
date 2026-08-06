from rest_framework.permissions import BasePermission, SAFE_METHODS


class DocumentPermission(BasePermission):

    def has_permission(self, request, view):

        if not request.user.is_authenticated:
            return False

        if request.user.role in ["ADMIN", "HR"]:
            return True

        if request.user.role in ["MANAGER", "EMPLOYEE"]:
            return request.method in SAFE_METHODS

        return False