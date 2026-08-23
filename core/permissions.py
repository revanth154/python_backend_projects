from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdmin(BasePermission):
    """Full access - admin/HR-admin role only."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "ADMIN")


class IsHR(BasePermission):
    """HR role - manage employee data, payroll, leave approvals, recruitment."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ("ADMIN", "HR"))


class IsManager(BasePermission):
    """Manager role - approve leave/attendance for direct reports, manage projects."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in ("ADMIN", "HR", "MANAGER"))


class IsOwnerOrHR(BasePermission):
    """Object-level: owner of the record, or HR/Admin, can access. Others get read-only if listed as safe."""
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role in ("ADMIN", "HR"):
            return True
        owner = getattr(obj, "employee", None) or getattr(obj, "user", None) or getattr(obj, "recipient", None)
        owner_user = getattr(owner, "user", owner)
        if request.method in SAFE_METHODS:
            return owner_user == user
        return owner_user == user


class ReadOnlyOrHR(BasePermission):
    """Any authenticated user can read; only HR/Admin can write."""
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.role in ("ADMIN", "HR")
