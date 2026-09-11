"""
hrms.services.leave_service
=============================

Example service layer showing decorators, custom exceptions, DTOs, and
type hints used together the way they would be in a real HRMS module.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional

from hrms.decorators import audit_action, require_permission, timed_execution, validate_business_rules
from hrms.dto import LeaveRequestDTO, LeaveType
from hrms.exceptions import EmployeeNotFoundError, InsufficientLeaveBalanceError


@dataclass
class LeaveBalance:
    employee_id: int
    available: float
    reserved: float = 0.0


class EmployeeRepository:
    """Minimal repository stand-in with type-hinted methods."""

    def __init__(self, employees: Dict[int, Dict[str, Any]]) -> None:
        self._employees = employees

    def get(self, employee_id: int) -> Dict[str, Any]:
        try:
            return self._employees[employee_id]
        except KeyError as exc:
            raise EmployeeNotFoundError(employee_id=employee_id) from exc


class LeaveBalanceRepository:
    def __init__(self, balances: Dict[int, LeaveBalance]) -> None:
        self._balances = balances

    def get(self, employee_id: int) -> LeaveBalance:
        return self._balances[employee_id]

    def save(self, balance: LeaveBalance) -> None:
        self._balances[balance.employee_id] = balance


# ---------------------------------------------------------------------------
# Business rules (used with @validate_business_rules)
# ---------------------------------------------------------------------------

def _leave_dates_are_valid(*args: Any, **_: Any) -> Optional[str]:
    # `validate_business_rules` calls this rule with the SAME
    # (*args, **kwargs) the decorated method receives -- which, for an
    # instance method, includes `self` as the first positional arg.
    # Pulling the DTO out by type keeps the rule usable whether it's
    # applied to a bound method or a plain function.
    dto = next((a for a in args if isinstance(a, LeaveRequestDTO)), None)
    if dto is not None and dto.start_date < date.today():
        return "start_date cannot be in the past"
    return None


class LeaveService:
    """
    Service-layer class for leave management. Every public method has
    full type hints on parameters and return values, per Task 5.
    """

    def __init__(
        self,
        employee_repo: EmployeeRepository,
        balance_repo: LeaveBalanceRepository,
    ) -> None:
        self.employee_repo = employee_repo
        self.balance_repo = balance_repo

    @audit_action("LEAVE_REQUESTED")
    @timed_execution
    @validate_business_rules(_leave_dates_are_valid)
    def request_leave(self, dto: LeaveRequestDTO, *, user: Any = None) -> LeaveRequestDTO:
        """Validate and register a new leave request. Returns the accepted DTO."""
        employee = self.employee_repo.get(dto.employee_id)  # raises EmployeeNotFoundError
        balance = self.balance_repo.get(dto.employee_id)

        if dto.requested_days > balance.available:
            raise InsufficientLeaveBalanceError(
                employee_id=dto.employee_id,
                requested_days=dto.requested_days,
                available_days=balance.available,
            )
        return dto

    @require_permission("leave.approve")
    @audit_action("LEAVE_APPROVED")
    @timed_execution
    def approve_leave(
        self,
        dto: LeaveRequestDTO,
        *,
        user: Any,
    ) -> LeaveBalance:
        """
        Approve a previously requested leave, deducting it from the
        employee's balance. Requires the `leave.approve` permission.
        """
        balance = self.balance_repo.get(dto.employee_id)
        if dto.requested_days > balance.available:
            raise InsufficientLeaveBalanceError(
                employee_id=dto.employee_id,
                requested_days=dto.requested_days,
                available_days=balance.available,
            )
        balance.available -= dto.requested_days
        self.balance_repo.save(balance)
        return balance

    def list_leave_types(self) -> List[LeaveType]:
        """Return all supported leave types (simple typed getter)."""
        return list(LeaveType)


__all__ = [
    "LeaveBalance",
    "EmployeeRepository",
    "LeaveBalanceRepository",
    "LeaveService",
]
