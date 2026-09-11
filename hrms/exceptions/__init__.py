"""
hrms.exceptions
===============

Centralized exception hierarchy for the HRMS application.

Design goals
------------
1. A single root exception (`HRMSError`) so calling code / middleware
   can catch "any HRMS domain error" with one except clause.
2. Sub-hierarchies per domain (Employee, Payroll, Leave, Asset, Workflow)
   so callers can be as broad or as narrow as they need.
3. Every exception carries a machine-readable `code` and an optional
   `context` dict, so a DRF exception handler (or any API layer) can
   turn these into consistent JSON error responses without special
   casing every exception class.

Usage
-----
    raise EmployeeNotFoundError(employee_id=42)

    try:
        ...
    except HRMSError as exc:
        logger.error("HRMS error: %s", exc, extra=exc.context)
        return error_response(exc)
"""
from __future__ import annotations

from typing import Any, Dict, Optional


class HRMSError(Exception):
    """
    Root of the HRMS exception hierarchy.

    Every custom exception in the system should ultimately inherit from
    this class (directly or via one of the domain base classes below).

    Attributes
    ----------
    code:
        A short, stable, machine-readable identifier (e.g.
        "EMPLOYEE_NOT_FOUND"). Safe to expose to API clients.
    message:
        Human readable message (also available via str(exc)).
    context:
        Arbitrary extra data useful for logging / debugging / API
        responses (ids, states, amounts, etc). Should NOT contain
        sensitive data (passwords, tokens, full PII).
    """

    #: Default machine-readable code; subclasses should override.
    default_code: str = "HRMS_ERROR"

    #: Default HTTP status a web layer should map this exception to.
    http_status: int = 400

    def __init__(
        self,
        message: Optional[str] = None,
        *,
        code: Optional[str] = None,
        **context: Any,
    ) -> None:
        self.code = code or self.default_code
        self.context: Dict[str, Any] = context
        self.message = message or self._default_message()
        super().__init__(self.message)

    def _default_message(self) -> str:
        """Build a reasonable default message from context if none given."""
        if self.context:
            details = ", ".join(f"{k}={v!r}" for k, v in self.context.items())
            return f"{self.__class__.__name__} ({details})"
        return self.__class__.__name__

    def to_dict(self) -> Dict[str, Any]:
        """Serialize into a dict suitable for an API error response."""
        return {
            "error_code": self.code,
            "message": self.message,
            "details": self.context,
        }

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<{self.__class__.__name__} code={self.code!r} context={self.context!r}>"


# ---------------------------------------------------------------------------
# Domain base classes
# ---------------------------------------------------------------------------

class EmployeeError(HRMSError):
    """Base class for all employee-related errors."""
    default_code = "EMPLOYEE_ERROR"


class PayrollError(HRMSError):
    """Base class for all payroll-related errors."""
    default_code = "PAYROLL_ERROR"


class LeaveError(HRMSError):
    """Base class for all leave-management errors."""
    default_code = "LEAVE_ERROR"


class AssetError(HRMSError):
    """Base class for all asset-management errors."""
    default_code = "ASSET_ERROR"


class WorkflowError(HRMSError):
    """Base class for all workflow/state-machine errors."""
    default_code = "WORKFLOW_ERROR"


# ---------------------------------------------------------------------------
# Concrete exceptions (as required by the task)
# ---------------------------------------------------------------------------

class EmployeeNotFoundError(EmployeeError):
    """Raised when an employee record cannot be located."""
    default_code = "EMPLOYEE_NOT_FOUND"
    http_status = 404

    def __init__(self, employee_id: Any = None, **context: Any) -> None:
        super().__init__(
            message=f"Employee with id={employee_id!r} was not found."
            if employee_id is not None
            else None,
            employee_id=employee_id,
            **context,
        )


class PayrollAlreadyProcessedError(PayrollError):
    """Raised when attempting to reprocess a payroll run that is already closed."""
    default_code = "PAYROLL_ALREADY_PROCESSED"
    http_status = 409

    def __init__(
        self,
        payroll_run_id: Any = None,
        processed_on: Any = None,
        **context: Any,
    ) -> None:
        message = None
        if payroll_run_id is not None:
            message = f"Payroll run {payroll_run_id!r} has already been processed"
            if processed_on is not None:
                message += f" on {processed_on}"
            message += "."
        super().__init__(
            message=message,
            payroll_run_id=payroll_run_id,
            processed_on=processed_on,
            **context,
        )


class InsufficientLeaveBalanceError(LeaveError):
    """Raised when an employee requests more leave than their balance allows."""
    default_code = "INSUFFICIENT_LEAVE_BALANCE"
    http_status = 422

    def __init__(
        self,
        employee_id: Any = None,
        requested_days: Any = None,
        available_days: Any = None,
        **context: Any,
    ) -> None:
        message = None
        if requested_days is not None and available_days is not None:
            message = (
                f"Requested {requested_days} day(s) of leave but only "
                f"{available_days} day(s) are available."
            )
        super().__init__(
            message=message,
            employee_id=employee_id,
            requested_days=requested_days,
            available_days=available_days,
            **context,
        )


class AssetAlreadyAssignedError(AssetError):
    """Raised when trying to assign an asset that is already assigned to someone."""
    default_code = "ASSET_ALREADY_ASSIGNED"
    http_status = 409

    def __init__(
        self,
        asset_id: Any = None,
        assigned_to: Any = None,
        **context: Any,
    ) -> None:
        message = None
        if asset_id is not None:
            message = f"Asset {asset_id!r} is already assigned"
            if assigned_to is not None:
                message += f" to employee {assigned_to!r}"
            message += "."
        super().__init__(
            message=message,
            asset_id=asset_id,
            assigned_to=assigned_to,
            **context,
        )


class InvalidWorkflowStateError(WorkflowError):
    """Raised when a workflow transition is attempted from/to an invalid state."""
    default_code = "INVALID_WORKFLOW_STATE"
    http_status = 409

    def __init__(
        self,
        current_state: Any = None,
        attempted_transition: Any = None,
        allowed_transitions: Any = None,
        **context: Any,
    ) -> None:
        message = None
        if current_state is not None and attempted_transition is not None:
            message = (
                f"Cannot transition from {current_state!r} via "
                f"{attempted_transition!r}."
            )
            if allowed_transitions:
                message += f" Allowed transitions: {list(allowed_transitions)}."
        super().__init__(
            message=message,
            current_state=current_state,
            attempted_transition=attempted_transition,
            allowed_transitions=allowed_transitions,
            **context,
        )


__all__ = [
    "HRMSError",
    "EmployeeError",
    "PayrollError",
    "LeaveError",
    "AssetError",
    "WorkflowError",
    "EmployeeNotFoundError",
    "PayrollAlreadyProcessedError",
    "InsufficientLeaveBalanceError",
    "AssetAlreadyAssignedError",
    "InvalidWorkflowStateError",
]
