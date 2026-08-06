from rest_framework.permissions import BasePermission


class IsHR(BasePermission):
    """
    Allows access only to HR users.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "HR"
        )


class IsRecruiter(BasePermission):
    """
    Allows access only to Recruiters.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "RECRUITER"
        )


class IsHiringManager(BasePermission):
    """
    Allows access only to Hiring Managers.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == "MANAGER"
        )


class IsHROrRecruiter(BasePermission):
    """
    HR and Recruiters can manage recruitment.
    """

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role in [
                "HR",
                "RECRUITER",
            ]
        )