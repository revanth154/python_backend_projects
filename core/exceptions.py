"""
Custom exception classes for business-logic errors.

Views/services should raise `APIError` (or one of its subclasses below)
instead of returning ad-hoc Response objects. The global exception handler
in core/exception_handler.py turns any APIError into the standard envelope:

{
    "success": false,
    "message": "...",
    "error_code": "EMPLOYEE_NOT_FOUND",
    "details": {}
}

Usage
-----
    from core.exceptions import NotFoundError
    from core import error_codes

    def get_employee(employee_id):
        try:
            return Employee.objects.get(pk=employee_id)
        except Employee.DoesNotExist:
            raise NotFoundError(
                error_codes.EMPLOYEE_NOT_FOUND,
                details={"employee_id": employee_id},
            )
"""

from __future__ import annotations

from typing import Any

from core.error_codes import get_error_spec


class APIError(Exception):
    """Base class for all business/domain errors raised deliberately by
    application code. Carries everything the exception handler needs to
    build the standard error envelope."""

    def __init__(
        self,
        error_code: str,
        message: str | None = None,
        details: dict[str, Any] | None = None,
        http_status: int | None = None,
    ):
        spec = get_error_spec(error_code)
        self.error_code = error_code
        self.message = message or spec.default_message
        self.details = details or {}
        self.http_status = http_status or spec.http_status
        super().__init__(self.message)


class ValidationAPIError(APIError):
    """400 — malformed / semantically invalid input that DRF's own
    ValidationError doesn't already cover (e.g. cross-field business rules)."""
    pass


class NotFoundError(APIError):
    """404 — resource does not exist."""
    pass


class ConflictError(APIError):
    """409 — request conflicts with current state (duplicate, already
    processed, already assigned, concurrent modification, etc.)."""
    pass


class PermissionAPIError(APIError):
    """403 — authenticated but not allowed to perform this action."""
    pass


class UnprocessableEntityError(APIError):
    """422 — well-formed request that fails a business rule
    (e.g. insufficient leave balance)."""
    pass


class ServiceUnavailableError(APIError):
    """503 — a downstream dependency (payroll engine, biometric device,
    file storage) is unavailable. Safe to retry."""
    pass


class IdempotencyConflictError(ConflictError):
    """Raised by the idempotency layer when a request with a key that is
    still IN_PROGRESS is retried, or a completed request is retried with a
    different payload than the original."""
    pass
