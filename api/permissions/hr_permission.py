from rest_framework import permissions

class HRPermission(permissions.BasePermission):
    """
    Allows HR users to Create and Update (any action except Delete).
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        
        if request.user.role == 'HR':
            # HR cannot perform DELETE operations
            if request.method == 'DELETE':
                return False
            return True
        return False

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)
