from common.queries.base import BaseQuery
from leave.models import LeaveRequest, LeaveBalance


class LeaveRequestQuery(BaseQuery):
    model = LeaveRequest

    @classmethod
    def base_queryset(cls):
        return LeaveRequest.objects.select_related("employee", "leave_type", "approved_by")

    @classmethod
    def pending_for_manager(cls, manager_id):
        return cls.base_queryset().filter(
            employee__manager_id=manager_id, status=LeaveRequest.Status.PENDING
        )

    @classmethod
    def history_for_employee(cls, employee_id):
        return cls.base_queryset().filter(employee_id=employee_id).order_by("-start_date")


class LeaveBalanceQuery(BaseQuery):
    model = LeaveBalance

    @classmethod
    def for_employee_and_year(cls, employee_id, year):
        return LeaveBalance.objects.filter(employee_id=employee_id, year=year).select_related("leave_type")

    @classmethod
    def get_or_none(cls, employee_id, leave_type_id, year):
        return LeaveBalance.objects.filter(
            employee_id=employee_id, leave_type_id=leave_type_id, year=year
        ).first()
