"""
Read/query layer for Employee. Centralizes select_related/prefetch patterns
that were previously duplicated (and inconsistently optimized — some views
N+1'd on department/designation) across four different views.
"""
from common.queries.base import BaseQuery
from employee.models import Employee


class EmployeeQuery(BaseQuery):
    model = Employee

    @classmethod
    def base_queryset(cls):
        return Employee.objects.select_related("department", "designation", "manager", "user")

    @classmethod
    def active_in_department(cls, department_id):
        return cls.base_queryset().filter(department_id=department_id, status=Employee.Status.ACTIVE)

    @classmethod
    def direct_reports_of(cls, manager_id):
        return cls.base_queryset().filter(manager_id=manager_id)

    @classmethod
    def search(cls, *, department_id=None, status=None, query=None):
        qs = cls.base_queryset()
        if department_id:
            qs = qs.filter(department_id=department_id)
        if status:
            qs = qs.filter(status=status)
        if query:
            from django.db.models import Q
            qs = qs.filter(
                Q(employee_code__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
            )
        return qs.distinct()
