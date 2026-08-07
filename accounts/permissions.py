from rest_framework import permissions
from accounts.security import log_security_event, get_client_ip

class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.owner == request.user


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        is_auth = request.user and request.user.is_authenticated
        if not is_auth:
            return False
        
        has_perm = (request.user.role == 'ADMIN')
        if not has_perm:
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details=f"User {request.user.email} (role: {request.user.role}) attempted to access {request.get_full_path()} which requires Admin role."
            )
        return has_perm


class IsHR(permissions.BasePermission):
    def has_permission(self, request, view):
        is_auth = request.user and request.user.is_authenticated
        if not is_auth:
            return False
        
        has_perm = (request.user.role == 'HR')
        if not has_perm:
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details=f"User {request.user.email} (role: {request.user.role}) attempted to access {request.get_full_path()} which requires HR role."
            )
        return has_perm


class IsManager(permissions.BasePermission):
    def has_permission(self, request, view):
        is_auth = request.user and request.user.is_authenticated
        if not is_auth:
            return False
        
        has_perm = (request.user.role == 'MANAGER')
        if not has_perm:
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details=f"User {request.user.email} (role: {request.user.role}) attempted to access {request.get_full_path()} which requires Manager role."
            )
        return has_perm


class IsEmployee(permissions.BasePermission):
    def has_permission(self, request, view):
        is_auth = request.user and request.user.is_authenticated
        if not is_auth:
            return False
        
        has_perm = (request.user.role == 'EMPLOYEE')
        if not has_perm:
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details=f"User {request.user.email} (role: {request.user.role}) attempted to access {request.get_full_path()} which requires Employee role."
            )
        return has_perm


class IsSelfOrAdminOrHR(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if not (request.user and request.user.is_authenticated):
            return False
            
        if request.user.role in ['ADMIN', 'HR']:
            return True
        
        from employees.models import Employee
        from django.contrib.auth import get_user_model
        User = get_user_model()

        has_perm = False
        if isinstance(obj, Employee):
            has_perm = (obj.employee_id == request.user.employee_id)
        elif isinstance(obj, User):
            has_perm = (obj == request.user)
            
        if not has_perm:
            ip = get_client_ip(request)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Permission Denied",
                status="Failure",
                details=f"User {request.user.email} (role: {request.user.role}) attempted to access object belonging to another employee."
            )
        return has_perm