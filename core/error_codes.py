"""
Centralized, reusable business error codes for the HRMS project.

RULES
-----
1. Every error code used anywhere in the codebase MUST be declared here first.
   This keeps the set of codes finite, documented, and greppable.
2. Codes are UPPER_SNAKE_CASE strings — stable identifiers that frontend /
   mobile / integration clients can switch on. Never change an existing code's
   string value once shipped; add a new one instead and deprecate the old one
   in ERROR_CODE_REGISTRY (mark deprecated=True), don't delete it.
3. Each code maps to a default (message, http_status). Views/services may
   override the message per-call (e.g. to include the specific employee id)
   but should NOT override the http_status casually — consistency is the
   entire point of this file.

Add new codes at the bottom of the relevant section, never renumber/reorder
existing ones (some clients may log them positionally in dashboards).
"""

from __future__ import annotations

from dataclasses import dataclass
from http import HTTPStatus


@dataclass(frozen=True)
class ErrorSpec:
    code: str
    default_message: str
    http_status: int
    deprecated: bool = False


# ---------------------------------------------------------------------------
# GENERIC / FRAMEWORK-LEVEL (raised by the global exception handler itself)
# ---------------------------------------------------------------------------
VALIDATION_ERROR = "VALIDATION_ERROR"
AUTHENTICATION_FAILED = "AUTHENTICATION_FAILED"
INVALID_TOKEN = "INVALID_TOKEN"
TOKEN_EXPIRED = "TOKEN_EXPIRED"
PERMISSION_DENIED = "PERMISSION_DENIED"
UNAUTHORIZED_ACCESS = "UNAUTHORIZED_ACCESS"
NOT_FOUND = "NOT_FOUND"
METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
THROTTLED = "THROTTLED"
CONFLICT = "CONFLICT"
DUPLICATE_REQUEST = "DUPLICATE_REQUEST"
DATABASE_ERROR = "DATABASE_ERROR"
INTEGRITY_ERROR = "INTEGRITY_ERROR"
INVALID_FILE = "INVALID_FILE"
PAYLOAD_TOO_LARGE = "PAYLOAD_TOO_LARGE"
INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"
SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"

# ---------------------------------------------------------------------------
# EMPLOYEE / ONBOARDING
# ---------------------------------------------------------------------------
EMPLOYEE_NOT_FOUND = "EMPLOYEE_NOT_FOUND"
DUPLICATE_EMPLOYEE = "DUPLICATE_EMPLOYEE"
EMPLOYEE_ALREADY_ONBOARDED = "EMPLOYEE_ALREADY_ONBOARDED"
INVALID_EMPLOYEE_STATUS_TRANSITION = "INVALID_EMPLOYEE_STATUS_TRANSITION"
DEPARTMENT_NOT_FOUND = "DEPARTMENT_NOT_FOUND"
MANAGER_NOT_FOUND = "MANAGER_NOT_FOUND"

# ---------------------------------------------------------------------------
# LEAVE MANAGEMENT
# ---------------------------------------------------------------------------
INSUFFICIENT_LEAVE_BALANCE = "INSUFFICIENT_LEAVE_BALANCE"
LEAVE_ALREADY_APPLIED = "LEAVE_ALREADY_APPLIED"
LEAVE_ALREADY_APPROVED = "LEAVE_ALREADY_APPROVED"
LEAVE_ALREADY_REJECTED = "LEAVE_ALREADY_REJECTED"
LEAVE_ALREADY_CANCELLED = "LEAVE_ALREADY_CANCELLED"
LEAVE_OVERLAPS_EXISTING = "LEAVE_OVERLAPS_EXISTING"
LEAVE_WINDOW_CLOSED = "LEAVE_WINDOW_CLOSED"
INVALID_LEAVE_DATE_RANGE = "INVALID_LEAVE_DATE_RANGE"

# ---------------------------------------------------------------------------
# ATTENDANCE
# ---------------------------------------------------------------------------
INVALID_ATTENDANCE = "INVALID_ATTENDANCE"
ATTENDANCE_ALREADY_MARKED = "ATTENDANCE_ALREADY_MARKED"
CHECKOUT_BEFORE_CHECKIN = "CHECKOUT_BEFORE_CHECKIN"

# ---------------------------------------------------------------------------
# PAYROLL
# ---------------------------------------------------------------------------
PAYROLL_ALREADY_PROCESSED = "PAYROLL_ALREADY_PROCESSED"
PAYROLL_IN_PROGRESS = "PAYROLL_IN_PROGRESS"
PAYROLL_PERIOD_LOCKED = "PAYROLL_PERIOD_LOCKED"
PAYROLL_PERIOD_NOT_FOUND = "PAYROLL_PERIOD_NOT_FOUND"
INVALID_SALARY_STRUCTURE = "INVALID_SALARY_STRUCTURE"

# ---------------------------------------------------------------------------
# ASSETS
# ---------------------------------------------------------------------------
ASSET_NOT_FOUND = "ASSET_NOT_FOUND"
ASSET_ALREADY_ASSIGNED = "ASSET_ALREADY_ASSIGNED"
ASSET_NOT_ASSIGNED = "ASSET_NOT_ASSIGNED"
ASSET_UNDER_MAINTENANCE = "ASSET_UNDER_MAINTENANCE"

# ---------------------------------------------------------------------------
# REGISTRY — used by the exception handler to look up (message, status)
# ---------------------------------------------------------------------------
ERROR_CODE_REGISTRY: dict[str, ErrorSpec] = {
    VALIDATION_ERROR: ErrorSpec(VALIDATION_ERROR, "One or more fields are invalid.", HTTPStatus.BAD_REQUEST),
    AUTHENTICATION_FAILED: ErrorSpec(AUTHENTICATION_FAILED, "Authentication credentials were not provided or are invalid.", HTTPStatus.UNAUTHORIZED),
    INVALID_TOKEN: ErrorSpec(INVALID_TOKEN, "The provided token is invalid.", HTTPStatus.UNAUTHORIZED),
    TOKEN_EXPIRED: ErrorSpec(TOKEN_EXPIRED, "The provided token has expired.", HTTPStatus.UNAUTHORIZED),
    PERMISSION_DENIED: ErrorSpec(PERMISSION_DENIED, "You do not have permission to perform this action.", HTTPStatus.FORBIDDEN),
    UNAUTHORIZED_ACCESS: ErrorSpec(UNAUTHORIZED_ACCESS, "You are not authorized to access this resource.", HTTPStatus.FORBIDDEN),
    NOT_FOUND: ErrorSpec(NOT_FOUND, "The requested resource was not found.", HTTPStatus.NOT_FOUND),
    METHOD_NOT_ALLOWED: ErrorSpec(METHOD_NOT_ALLOWED, "This HTTP method is not allowed on this endpoint.", HTTPStatus.METHOD_NOT_ALLOWED),
    THROTTLED: ErrorSpec(THROTTLED, "Too many requests. Please try again later.", HTTPStatus.TOO_MANY_REQUESTS),
    CONFLICT: ErrorSpec(CONFLICT, "The request could not be completed due to a conflict with the current state.", HTTPStatus.CONFLICT),
    DUPLICATE_REQUEST: ErrorSpec(DUPLICATE_REQUEST, "This request has already been processed.", HTTPStatus.CONFLICT),
    DATABASE_ERROR: ErrorSpec(DATABASE_ERROR, "A database error occurred while processing your request.", HTTPStatus.INTERNAL_SERVER_ERROR),
    INTEGRITY_ERROR: ErrorSpec(INTEGRITY_ERROR, "The request violates a data integrity constraint.", HTTPStatus.CONFLICT),
    INVALID_FILE: ErrorSpec(INVALID_FILE, "The uploaded file is invalid or unsupported.", HTTPStatus.BAD_REQUEST),
    PAYLOAD_TOO_LARGE: ErrorSpec(PAYLOAD_TOO_LARGE, "The request payload is too large.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE),
    INTERNAL_SERVER_ERROR: ErrorSpec(INTERNAL_SERVER_ERROR, "An unexpected error occurred. Please try again later.", HTTPStatus.INTERNAL_SERVER_ERROR),
    SERVICE_UNAVAILABLE: ErrorSpec(SERVICE_UNAVAILABLE, "The service is temporarily unavailable.", HTTPStatus.SERVICE_UNAVAILABLE),

    EMPLOYEE_NOT_FOUND: ErrorSpec(EMPLOYEE_NOT_FOUND, "Employee not found.", HTTPStatus.NOT_FOUND),
    DUPLICATE_EMPLOYEE: ErrorSpec(DUPLICATE_EMPLOYEE, "An employee with these details already exists.", HTTPStatus.CONFLICT),
    EMPLOYEE_ALREADY_ONBOARDED: ErrorSpec(EMPLOYEE_ALREADY_ONBOARDED, "This employee has already been onboarded.", HTTPStatus.CONFLICT),
    INVALID_EMPLOYEE_STATUS_TRANSITION: ErrorSpec(INVALID_EMPLOYEE_STATUS_TRANSITION, "This employee status transition is not allowed.", HTTPStatus.BAD_REQUEST),
    DEPARTMENT_NOT_FOUND: ErrorSpec(DEPARTMENT_NOT_FOUND, "Department not found.", HTTPStatus.NOT_FOUND),
    MANAGER_NOT_FOUND: ErrorSpec(MANAGER_NOT_FOUND, "Manager not found.", HTTPStatus.NOT_FOUND),

    INSUFFICIENT_LEAVE_BALANCE: ErrorSpec(INSUFFICIENT_LEAVE_BALANCE, "Insufficient leave balance for this request.", HTTPStatus.BAD_REQUEST),
    LEAVE_ALREADY_APPLIED: ErrorSpec(LEAVE_ALREADY_APPLIED, "A leave request for this period already exists.", HTTPStatus.CONFLICT),
    LEAVE_ALREADY_APPROVED: ErrorSpec(LEAVE_ALREADY_APPROVED, "This leave request has already been approved.", HTTPStatus.CONFLICT),
    LEAVE_ALREADY_REJECTED: ErrorSpec(LEAVE_ALREADY_REJECTED, "This leave request has already been rejected.", HTTPStatus.CONFLICT),
    LEAVE_ALREADY_CANCELLED: ErrorSpec(LEAVE_ALREADY_CANCELLED, "This leave request has already been cancelled.", HTTPStatus.CONFLICT),
    LEAVE_OVERLAPS_EXISTING: ErrorSpec(LEAVE_OVERLAPS_EXISTING, "This leave request overlaps with an existing leave.", HTTPStatus.CONFLICT),
    LEAVE_WINDOW_CLOSED: ErrorSpec(LEAVE_WINDOW_CLOSED, "The window for applying/modifying this leave has closed.", HTTPStatus.BAD_REQUEST),
    INVALID_LEAVE_DATE_RANGE: ErrorSpec(INVALID_LEAVE_DATE_RANGE, "The leave date range is invalid.", HTTPStatus.BAD_REQUEST),

    INVALID_ATTENDANCE: ErrorSpec(INVALID_ATTENDANCE, "The attendance record is invalid.", HTTPStatus.BAD_REQUEST),
    ATTENDANCE_ALREADY_MARKED: ErrorSpec(ATTENDANCE_ALREADY_MARKED, "Attendance has already been marked for this period.", HTTPStatus.CONFLICT),
    CHECKOUT_BEFORE_CHECKIN: ErrorSpec(CHECKOUT_BEFORE_CHECKIN, "Checkout time cannot be before check-in time.", HTTPStatus.BAD_REQUEST),

    PAYROLL_ALREADY_PROCESSED: ErrorSpec(PAYROLL_ALREADY_PROCESSED, "Payroll for this period has already been processed.", HTTPStatus.CONFLICT),
    PAYROLL_IN_PROGRESS: ErrorSpec(PAYROLL_IN_PROGRESS, "Payroll for this period is currently being processed by another request.", HTTPStatus.CONFLICT),
    PAYROLL_PERIOD_LOCKED: ErrorSpec(PAYROLL_PERIOD_LOCKED, "This payroll period is locked and cannot be modified.", HTTPStatus.CONFLICT),
    PAYROLL_PERIOD_NOT_FOUND: ErrorSpec(PAYROLL_PERIOD_NOT_FOUND, "Payroll period not found.", HTTPStatus.NOT_FOUND),
    INVALID_SALARY_STRUCTURE: ErrorSpec(INVALID_SALARY_STRUCTURE, "The salary structure configuration is invalid.", HTTPStatus.BAD_REQUEST),

    ASSET_NOT_FOUND: ErrorSpec(ASSET_NOT_FOUND, "Asset not found.", HTTPStatus.NOT_FOUND),
    ASSET_ALREADY_ASSIGNED: ErrorSpec(ASSET_ALREADY_ASSIGNED, "This asset is already assigned to another employee.", HTTPStatus.CONFLICT),
    ASSET_NOT_ASSIGNED: ErrorSpec(ASSET_NOT_ASSIGNED, "This asset is not currently assigned.", HTTPStatus.BAD_REQUEST),
    ASSET_UNDER_MAINTENANCE: ErrorSpec(ASSET_UNDER_MAINTENANCE, "This asset is under maintenance and cannot be assigned.", HTTPStatus.CONFLICT),
}


def get_error_spec(code: str) -> ErrorSpec:
    """Fetch the ErrorSpec for a code, falling back to a 500 if the code
    was never registered (this itself indicates a developer error — codes
    must always be registered above)."""
    return ERROR_CODE_REGISTRY.get(
        code,
        ErrorSpec(code, "An unexpected error occurred.", HTTPStatus.INTERNAL_SERVER_ERROR),
    )
