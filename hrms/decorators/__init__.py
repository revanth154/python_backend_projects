"""
hrms.decorators
===============

Reusable decorators for HRMS service/view functions:

    - @require_permission("leave.approve")   -> permission checking
    - @audit_action("LEAVE_APPROVED")        -> audit logging
    - @timed_execution                       -> execution timing
    - @validate_business_rules(rule1, rule2) -> business validation

All decorators use `functools.wraps` so introspection (name, docstring,
signature) on the wrapped function is preserved, and they can be freely
stacked in any order that makes sense, e.g.:

    @audit_action("LEAVE_APPROVED")
    @timed_execution
    @require_permission("leave.approve")
    @validate_business_rules(leave_request_is_pending, leave_dates_are_valid)
    def approve_leave(request, leave_request_id: int) -> "LeaveRequest":
        ...
"""
from __future__ import annotations

import functools
import inspect
import logging
import time
from typing import Any, Callable, Iterable, TypeVar

from hrms.exceptions import HRMSError

logger = logging.getLogger("hrms.audit")
perf_logger = logging.getLogger("hrms.performance")

F = TypeVar("F", bound=Callable[..., Any])


# ---------------------------------------------------------------------------
# 1. Permission checking
# ---------------------------------------------------------------------------

class PermissionDenied(HRMSError):
    """Raised when the acting user lacks a required permission."""
    default_code = "PERMISSION_DENIED"
    http_status = 403


def _extract_user(args: tuple, kwargs: dict) -> Any:
    """
    Best-effort extraction of the acting user from common call shapes:

    - a Django view: first positional arg is `request` with `.user`
    - a service method: `user=` keyword argument
    - a bound method: `self.user` (rare, but supported)
    """
    if "user" in kwargs:
        return kwargs["user"]
    for arg in args:
        user = getattr(arg, "user", None)
        if user is not None:
            return user
    return None


def require_permission(*permissions: str) -> Callable[[F], F]:
    """
    Decorator factory: ensure the acting user has ALL given permissions
    (Django's `user.has_perm(codename)` convention) before running the
    wrapped function.

    Works transparently with Django views (`request.user`) and with
    plain service functions called as `func(..., user=some_user)`.

    Raises
    ------
    PermissionDenied
        If the user is missing, or is missing any required permission.
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user = _extract_user(args, kwargs)
            if user is None or not getattr(user, "is_authenticated", True):
                raise PermissionDenied(
                    f"Authentication required to call {func.__name__}.",
                    function=func.__name__,
                    required_permissions=list(permissions),
                )
            missing = [
                perm for perm in permissions
                if not user.has_perm(perm)
            ]
            if missing:
                raise PermissionDenied(
                    f"User {getattr(user, 'id', user)!r} is missing "
                    f"permission(s) {missing} required by {func.__name__}.",
                    function=func.__name__,
                    user_id=getattr(user, "id", None),
                    missing_permissions=missing,
                )
            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator


# ---------------------------------------------------------------------------
# 2. Audit logging
# ---------------------------------------------------------------------------

def audit_action(action_name: str, *, log_args: bool = True) -> Callable[[F], F]:
    """
    Decorator factory: emit a structured audit log entry every time the
    wrapped function is called, including whether it succeeded or
    raised, and (optionally) a redacted view of its arguments.

    In a real HRMS this would typically also write to an `AuditLog`
    model; the logger call below is where that persistence hook goes.
    """

    def decorator(func: F) -> F:
        sig = inspect.signature(func)

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            user = _extract_user(args, kwargs)
            bound_args = {}
            if log_args:
                try:
                    bound = sig.bind_partial(*args, **kwargs)
                    bound_args = {
                        k: v for k, v in bound.arguments.items()
                        if k not in ("request", "self")
                    }
                except TypeError:
                    bound_args = {"_unbound_args": True}

            # NOTE: LogRecord reserves several attribute names internally
            # (e.g. "args", "message", "module") -- passing those keys
            # via `extra=` raises a KeyError. We prefix our custom keys
            # with "audit_" to guarantee no collision.
            base_context = {
                "audit_action": action_name,
                "audit_function": func.__name__,
                "audit_user_id": getattr(user, "id", None),
                "audit_args": bound_args,
            }
            try:
                result = func(*args, **kwargs)
            except Exception as exc:
                logger.warning(
                    "AUDIT_FAILURE action=%s function=%s user=%s error=%s",
                    action_name, func.__name__, base_context["audit_user_id"], exc,
                    extra={**base_context, "audit_status": "failure", "audit_error": str(exc)},
                )
                raise
            else:
                logger.info(
                    "AUDIT_SUCCESS action=%s function=%s user=%s",
                    action_name, func.__name__, base_context["audit_user_id"],
                    extra={**base_context, "audit_status": "success"},
                )
                return result

        return wrapper  # type: ignore[return-value]

    return decorator


# ---------------------------------------------------------------------------
# 3. Execution timing
# ---------------------------------------------------------------------------

def timed_execution(func: F) -> F:
    """
    Decorator: log how long the wrapped function took to execute (in
    milliseconds), tagged with the function's qualified name. Useful
    for spotting slow payroll/report jobs without needing a profiler.

    Can be used bare (`@timed_execution`) since it takes no arguments.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            perf_logger.info(
                "TIMED function=%s elapsed_ms=%.2f",
                func.__qualname__, elapsed_ms,
                extra={"function": func.__qualname__, "elapsed_ms": elapsed_ms},
            )

    return wrapper  # type: ignore[return-value]


def timed_execution_threshold(max_ms: float) -> Callable[[F], F]:
    """
    Variant of `timed_execution` that only WARNS when execution exceeds
    `max_ms` milliseconds -- handy for enforcing SLAs on hot service
    methods (e.g. "payslip generation must take < 500ms").
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            result = func(*args, **kwargs)
            elapsed_ms = (time.perf_counter() - start) * 1000
            if elapsed_ms > max_ms:
                perf_logger.warning(
                    "SLOW function=%s elapsed_ms=%.2f threshold_ms=%.2f",
                    func.__qualname__, elapsed_ms, max_ms,
                )
            return result

        return wrapper  # type: ignore[return-value]

    return decorator


# ---------------------------------------------------------------------------
# 4. Business validation
# ---------------------------------------------------------------------------

class BusinessRuleViolation(HRMSError):
    """Raised when a business validation rule rejects the call."""
    default_code = "BUSINESS_RULE_VIOLATION"
    http_status = 422


#: A business rule is any callable `(*args, **kwargs) -> Optional[str]`.
#: It should return None (or a falsy value) when satisfied, or a
#: human-readable reason string when violated.
BusinessRule = Callable[..., Any]


def validate_business_rules(*rules: BusinessRule) -> Callable[[F], F]:
    """
    Decorator factory: run each rule callable against the SAME
    arguments the wrapped function receives, before calling it.

    Example
    -------
        def leave_dates_are_valid(employee, start_date, end_date, **_):
            if end_date < start_date:
                return "end_date cannot be before start_date"

        @validate_business_rules(leave_dates_are_valid)
        def request_leave(employee, start_date, end_date):
            ...
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            violations = []
            for rule in rules:
                reason = rule(*args, **kwargs)
                if reason:
                    violations.append(reason)
            if violations:
                raise BusinessRuleViolation(
                    f"{func.__name__} failed business validation: "
                    f"{'; '.join(violations)}",
                    function=func.__name__,
                    violations=violations,
                )
            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator


__all__ = [
    "PermissionDenied",
    "require_permission",
    "audit_action",
    "timed_execution",
    "timed_execution_threshold",
    "BusinessRuleViolation",
    "validate_business_rules",
]
