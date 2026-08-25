"""
Centralized exception hierarchy for the HRMS domain layer.

Views/serializers should never raise bare Exception or rely on Django's
ValidationError for business-rule failures. Services raise these instead,
and a single DRF exception handler (see common/utils/exception_handler.py)
maps them to consistent HTTP responses.
"""


class HRMSError(Exception):
    """Base class for all domain-level errors."""
    default_message = "An error occurred while processing your request."
    status_code = 400

    def __init__(self, message: str = None, **context):
        self.message = message or self.default_message
        self.context = context
        super().__init__(self.message)


class ValidationFailure(HRMSError):
    """Raised by validators when input fails a business rule."""
    default_message = "Validation failed."
    status_code = 400


class BusinessRuleViolation(HRMSError):
    """Raised by services when an operation violates a domain invariant
    (e.g. insufficient leave balance, overlapping bookings, closed payroll period)."""
    default_message = "This operation violates a business rule."
    status_code = 422


class ResourceNotFound(HRMSError):
    """Raised by the query layer when an expected record doesn't exist."""
    default_message = "The requested resource was not found."
    status_code = 404


class PermissionDeniedError(HRMSError):
    """Raised by services when the acting user lacks authority for the operation,
    as opposed to DRF's object-level permission checks."""
    default_message = "You do not have permission to perform this action."
    status_code = 403


class ConcurrencyConflict(HRMSError):
    """Raised when an optimistic-locking / race-condition check fails
    (e.g. two managers approving the same leave request simultaneously)."""
    default_message = "This record was modified by another process. Please retry."
    status_code = 409
