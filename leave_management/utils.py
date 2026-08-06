from django.shortcuts import get_object_or_404

from employees.models import Employee


def get_logged_in_employee(user):
    """
    Return the Employee object corresponding to the logged-in user.
    """

    return get_object_or_404(
        Employee,
        employee_id=user.employee_id,
    )