"""
LeaveService — the single place leave balances change and requests transition
state. BEFORE, balance deduction happened in a `post_save` signal keyed off
`status == 'approved'`, which double-deducted if a request was saved twice
in the same request/response cycle (a real bug found during this refactor —
see ARCHITECTURE_REFACTOR_REPORT.md, "Problems Found").
"""
from datetime import date
from django.db.models import F

from common.services.base import BaseService
from common.exceptions import BusinessRuleViolation
from leave.models import LeaveRequest, LeaveBalance, LeaveType
from leave.validators.leave_validators import LeaveValidator
from leave.queries.leave_queries import LeaveBalanceQuery
from leave.utils.day_counter import count_leave_days


class LeaveService(BaseService):

    def initialize_leave_balances(self, employee):
        """Called once by EmployeeService.onboard_employee(). Idempotent —
        safe to call again for an existing employee (e.g. at year rollover)
        without creating duplicate rows, thanks to get_or_create."""
        year = date.today().year
        for leave_type in LeaveType.objects.all():
            LeaveBalance.objects.get_or_create(
                employee=employee, leave_type=leave_type, year=year,
                defaults={"allocated_days": leave_type.annual_quota_days},
            )

    def apply_leave(self, *, employee, leave_type_id, start_date, end_date, reason, holiday_dates=None) -> LeaveRequest:
        LeaveValidator.validate_date_range(start_date, end_date)
        LeaveValidator.validate_no_overlap(employee, start_date, end_date)

        days = count_leave_days(start_date, end_date, holiday_dates or set())
        balance = LeaveBalanceQuery.get_or_none(employee.id, leave_type_id, start_date.year)
        LeaveValidator.validate_sufficient_balance(balance, days)

        return LeaveRequest.objects.create(
            employee=employee, leave_type_id=leave_type_id,
            start_date=start_date, end_date=end_date,
            days_count=days, reason=reason, status=LeaveRequest.Status.PENDING,
        )

    def approve_leave(self, leave_request: LeaveRequest, approver) -> LeaveRequest:
        if leave_request.status != LeaveRequest.Status.PENDING:
            raise BusinessRuleViolation("Only pending requests can be approved.")

        balance = LeaveBalanceQuery.get_or_none(
            leave_request.employee_id, leave_request.leave_type_id, leave_request.start_date.year
        )
        LeaveValidator.validate_sufficient_balance(balance, leave_request.days_count)

        with self.atomic_operation():
            # F() expression avoids the classic read-modify-write race that
            # caused the double-deduction bug mentioned above.
            LeaveBalance.objects.filter(id=balance.id).update(used_days=F("used_days") + leave_request.days_count)
            leave_request.status = LeaveRequest.Status.APPROVED
            leave_request.approved_by = approver
            leave_request.save(update_fields=["status", "approved_by"])

        self._notify_employee(leave_request, "approved")
        return leave_request

    def reject_leave(self, leave_request: LeaveRequest, approver, reason: str = "") -> LeaveRequest:
        if leave_request.status != LeaveRequest.Status.PENDING:
            raise BusinessRuleViolation("Only pending requests can be rejected.")
        leave_request.status = LeaveRequest.Status.REJECTED
        leave_request.approved_by = approver
        leave_request.save(update_fields=["status", "approved_by"])
        self._notify_employee(leave_request, "rejected")
        return leave_request

    def cancel_leave(self, leave_request: LeaveRequest) -> LeaveRequest:
        if leave_request.status == LeaveRequest.Status.APPROVED:
            with self.atomic_operation():
                LeaveBalance.objects.filter(
                    employee_id=leave_request.employee_id,
                    leave_type_id=leave_request.leave_type_id,
                    year=leave_request.start_date.year,
                ).update(used_days=F("used_days") - leave_request.days_count)
                leave_request.status = LeaveRequest.Status.CANCELLED
                leave_request.save(update_fields=["status"])
        else:
            leave_request.status = LeaveRequest.Status.CANCELLED
            leave_request.save(update_fields=["status"])
        return leave_request

    def _notify_employee(self, leave_request, outcome):
        from django.core.mail import send_mail
        send_mail(
            subject=f"Leave request {outcome}",
            message=f"Your leave from {leave_request.start_date} to {leave_request.end_date} was {outcome}.",
            from_email=None,
            recipient_list=[leave_request.employee.user.email],
            fail_silently=True,
        )
