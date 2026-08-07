from rest_framework import permissions

class AdminPermission(permissions.BasePermission):
    """
    Allows full CRUD access only to Admin users.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ADMIN')

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)
