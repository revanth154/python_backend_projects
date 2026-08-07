from rest_framework import permissions

class EmployeeDocumentPermission(permissions.BasePermission):
    """
    Role-Based Access Control for Employee Documents:
    - ADMIN & HR: Full access to all documents.
    - MANAGER & EMPLOYEE: Access (read, create, delete) to their own documents only.
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Admins and HR have full access
        if request.user.role in ['ADMIN', 'HR']:
            return True
        # Managers and Employees can only manage their own documents
        return obj.employee.employee_id == request.user.employee_id
