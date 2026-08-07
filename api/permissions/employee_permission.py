from rest_framework import permissions

class EmployeePermission(permissions.BasePermission):
    """
    Allows Employees to view their own profile/records only (SAFE methods).
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role in ['EMPLOYEE', 'MANAGER']:
            # Employees and Managers can only perform read actions (GET, HEAD, OPTIONS)
            return request.method in permissions.SAFE_METHODS
        return False

    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role in ['EMPLOYEE', 'MANAGER']:
            # Check if this is the employee's own record
            if hasattr(obj, 'employee_id'):
                return obj.employee_id == request.user.employee_id
            if hasattr(obj, 'employee') and hasattr(obj.employee, 'employee_id'):
                return obj.employee.employee_id == request.user.employee_id
            return False
        return False
