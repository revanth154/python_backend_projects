from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsNotificationOwner(BasePermission):
    """Only the owning user (or staff) may view/modify a notification."""

    def has_object_permission(self, request, view, obj):
        return obj.user_id == request.user.id or request.user.is_staff


class CanManageWorkflows(BasePermission):
    """Only staff/superusers may create or edit workflow definitions and templates."""
    message = "You do not have permission to manage workflows or templates."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user.is_staff or request.user.is_superuser)


class IsApprover(BasePermission):
    """Object-level check: is this user the designated approver for the current step?"""
    message = "You are not an authorized approver for this step."

    def has_object_permission(self, request, view, obj):
        step = getattr(obj, "current_step", None)
        if step is None:
            return False
        if request.user.is_superuser:
            return True
        if step.approver_user_id and step.approver_user_id == request.user.id:
            return True
        if step.approver_role_id and step.approver_role.user_set.filter(id=request.user.id).exists():
            return True
        return False
