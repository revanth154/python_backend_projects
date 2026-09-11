from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOrHRForWrite(BasePermission):
    """
    Admin: full access (view/create/update/delete).
    HR: can view/create/update, but NOT delete.
    Employee: read-only, restricted further at the view/object level.
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_admin_role:
            return True
        if user.is_hr_role:
            return request.method != "DELETE"
        # Employees: only safe (read) methods allowed at the general level
        return request.method in SAFE_METHODS


class IsAdminOrHR(BasePermission):
    """Strict Admin/HR-only access, regardless of HTTP method (e.g. report exports)."""

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_admin_role or user.is_hr_role))


class IsOwnerOrElevated(BasePermission):
    """
    Object-level permission for the Employee resource:
    - Admin/HR can view any employee record.
    - A plain Employee can only view their own record.
    """

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_admin_role or user.is_hr_role:
            return True
        return getattr(obj, "user_id", None) == user.id
