from rest_framework import permissions
from accounts.security import log_security_event, get_client_ip

# Import the granular permission classes
from api.permissions.admin_permission import AdminPermission
from api.permissions.hr_permission import HRPermission
from api.permissions.employee_permission import EmployeePermission

# Maintain original RBAC classes for backward compatibility
class EmployeeRBACPermission(permissions.BasePermission):
    """
    Role-Based Access Control for Employee APIs:
    - ADMIN: Full CRUD access.
    - HR: Create, Read, and Update access (no DELETE).
    - MANAGER: Read access to their own record only.
    - EMPLOYEE: Denied access (must use /api/v1/profile/).
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        # Admin has full access
        if request.user.role == 'ADMIN':
            return True
            
        # HR has access to all actions except DELETE
        if request.user.role == 'HR':
            if request.method == 'DELETE':
                ip = get_client_ip(request)
                log_security_event(
                    user=request.user,
                    ip_address=ip,
                    action="Permission Denied",
                    status="Failure",
                    details="HR role attempted to delete an employee record."
                )
                return False
            return True
            
        # Employees are forbidden from EmployeeViewSet (they only access profile API)
        if request.user.role == 'EMPLOYEE':
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details="Employee role attempted to access Employee list/detail views."
            )
            return False

        # Managers can only perform read actions (GET)
        if request.user.role == 'MANAGER':
            if request.method in permissions.SAFE_METHODS:
                return True
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details=f"Manager role attempted non-safe method {request.method} on employee record."
            )
            return False
            
        return False

    def has_object_permission(self, request, view, obj):
        # Admin and HR can access any employee object
        if request.user.role in ['ADMIN', 'HR']:
            return True
            
        # Managers can only access their own profile
        if request.user.role == 'MANAGER':
            has_perm = (obj.employee_id == request.user.employee_id)
            if not has_perm:
                ip = get_client_ip(request)
                log_security_event(
                    user=request.user,
                    ip_address=ip,
                    action="Permission Denied",
                    status="Failure",
                    details=f"Manager attempted to access another employee's record: {obj.employee_id}"
                )
            return has_perm
            
        return False


class DepartmentRBACPermission(permissions.BasePermission):
    """
    Role-Based Access Control for Department APIs:
    - ADMIN & HR: Full CRUD access.
    - Others: Read-only access.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role in ['ADMIN', 'HR']:
            return True
            
        if request.method in permissions.SAFE_METHODS:
            return True
            
        return False


class UserRBACPermission(permissions.BasePermission):
    """
    Role-Based Access Control for User APIs:
    - ADMIN: Full CRUD access.
    - HR: Read access to all users.
    - Any authenticated user: Retrieve and Update their own user profile.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role == 'ADMIN':
            return True
            
        # HR can view lists or details
        if request.user.role == 'HR':
            if request.method in permissions.SAFE_METHODS:
                return True
                
        # Employees / Managers can perform actions on their own record (checked in has_object_permission)
        return True

    def has_object_permission(self, request, view, obj):
        # Admin has full access
        if request.user.role == 'ADMIN':
            return True
            
        # HR can retrieve other users but not modify or delete
        if request.user.role == 'HR':
            if request.method in permissions.SAFE_METHODS:
                return True
                
        # Users can retrieve and update their own User instance
        return obj == request.user


class PayrollRBACPermission(permissions.BasePermission):
    """
    Role-Based Access Control for Payroll APIs:
    - ADMIN: Full CRUD access.
    - HR: Create, Read, and Update access (no DELETE).
    - EMPLOYEE / MANAGER: Read access to their own records only.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role == 'ADMIN':
            return True
            
        if request.user.role == 'HR':
            if request.method == 'DELETE':
                return False
            return True
            
        if request.user.role in ['EMPLOYEE', 'MANAGER']:
            if request.method in permissions.SAFE_METHODS:
                return True
            return False
            
        return False

    def has_object_permission(self, request, view, obj):
        if request.user.role in ['ADMIN', 'HR']:
            return True
            
        if request.user.role in ['EMPLOYEE', 'MANAGER']:
            return obj.employee.employee_id == request.user.employee_id
            
        return False


class AttendanceRBACPermission(permissions.BasePermission):
    """
    Role-Based Access Control for Attendance APIs:
    - ADMIN & HR: Full CRUD access.
    - MANAGER: Full CRUD access (to manage team attendance).
    - EMPLOYEE: Read-only access to their own attendance.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role in ['ADMIN', 'HR', 'MANAGER']:
            return True
            
        if request.user.role == 'EMPLOYEE':
            if request.method in permissions.SAFE_METHODS:
                return True
            return False
            
        return False

    def has_object_permission(self, request, view, obj):
        if request.user.role in ['ADMIN', 'HR', 'MANAGER']:
            return True
            
        if request.user.role == 'EMPLOYEE':
            return obj.employee.employee_id == request.user.employee_id
            
        return False
