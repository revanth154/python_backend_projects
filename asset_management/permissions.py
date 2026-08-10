""""
Role-based permissions (Module 10 target roles: Admin, IT Team, HR, Employee).
...
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.permissions import BasePermission, SAFE_METHODS


ROLE_ADMIN = "Admin"
ROLE_IT_TEAM = "IT Team"
ROLE_HR = "HR"
ROLE_EMPLOYEE = "Employee"

def get_user_role(user):
    if not user or not user.is_authenticated:
        return None
    role = getattr(user, "role", None)
    if role:
        return role
    if user.is_superuser:
        return ROLE_ADMIN
    group_names = set(user.groups.values_list("name", flat=True))
    for r in (ROLE_ADMIN, ROLE_IT_TEAM, ROLE_HR, ROLE_EMPLOYEE):
        if r in group_names:
            return r
    return ROLE_EMPLOYEE


def has_role(user, *roles):
    return get_user_role(user) in roles


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return has_role(request.user, ROLE_ADMIN)


class IsITTeam(BasePermission):
    def has_permission(self, request, view):
        return has_role(request.user, ROLE_ADMIN, ROLE_IT_TEAM)


class IsHR(BasePermission):
    def has_permission(self, request, view):
        return has_role(request.user, ROLE_ADMIN, ROLE_HR)


class IsEmployee(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class IsAdminOrITTeam(BasePermission):
    """Full write access to Asset CRUD & assignments. Reads open to any authenticated user."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return has_role(request.user, ROLE_ADMIN, ROLE_IT_TEAM)


class IsAdminOrITTeamStrict(BasePermission):
    """Admin/IT-Team only, for ALL methods including reads (e.g. reports)."""

    def has_permission(self, request, view):
        return has_role(request.user, ROLE_ADMIN, ROLE_IT_TEAM)


class IsOwnerOrITStaff(BasePermission):
    """
    For support tickets: employees can view/edit their own tickets;
    IT Team/Admin can view/edit all.
    """

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        role = get_user_role(request.user)
        if role in (ROLE_ADMIN, ROLE_IT_TEAM):
            return True
        # employee may only access their own ticket, and only read/create,
        # not edit resolution fields (enforced further in serializer/service)
        return getattr(obj, "employee_id", None) == request.user.id


class CanManageLicenses(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return has_role(request.user, ROLE_ADMIN, ROLE_IT_TEAM)
