"""
Global DRF exception handler.

Wire it up in settings.py:

    REST_FRAMEWORK = {
        "EXCEPTION_HANDLER": "core.exception_handler.hrms_exception_handler",
        ...
    }

Every exception raised inside a DRF view — whether a DRF built-in
(ValidationError, AuthenticationFailed, PermissionDenied, NotFound,
Throttled, ...), a Django DB exception (IntegrityError, DatabaseError), a
deliberate APIError, or a genuinely unexpected bug — is normalized into:

{
    "success": false,
    "message": "Unable to process request",
    "error_code": "EMPLOYEE_NOT_FOUND",
    "details": {}
}

with a matching HTTP status code, and logged with full context for
observability. Nothing should ever leak a raw Python traceback / stack
trace to the client.
"""

from __future__ import annotations

import logging
import uuid
from http import HTTPStatus

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import DatabaseError, IntegrityError
from django.http import Http404
from rest_framework import exceptions as drf_exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_default_exception_handler

from core import error_codes
from core.exceptions import APIError

logger = logging.getLogger("hrms.api")


def _envelope(message: str, error_code: str, details: dict | None = None) -> dict:
    return {
        "success": False,
        "message": message,
        "error_code": error_code,
        "details": details or {},
    }


def _flatten_drf_validation_detail(detail) -> dict:
    """DRF's ValidationError.detail can be a list, dict, or nested
    combination of ErrorDetail objects. Flatten it into a plain
    JSON-serializable dict of field -> [messages], which is what most
    frontends actually want to render inline under form fields."""
    if isinstance(detail, dict):
        return {field: [str(item) for item in (msgs if isinstance(msgs, list) else [msgs])]
                for field, msgs in detail.items()}
    if isinstance(detail, list):
        return {"non_field_errors": [str(item) for item in detail]}
    return {"non_field_errors": [str(detail)]}


# Map DRF/Django built-in exception types to our business error codes.
# Order matters: more specific classes are checked before general ones by
# isinstance below (drf_exceptions.NotFound is a subclass of APIException,
# so we check specific types first).
_EXCEPTION_CODE_MAP = (
    (drf_exceptions.NotAuthenticated, error_codes.AUTHENTICATION_FAILED),
    (drf_exceptions.AuthenticationFailed, error_codes.AUTHENTICATION_FAILED),
    (drf_exceptions.PermissionDenied, error_codes.PERMISSION_DENIED),
    (DjangoPermissionDenied, error_codes.PERMISSION_DENIED),
    (drf_exceptions.NotFound, error_codes.NOT_FOUND),
    (Http404, error_codes.NOT_FOUND),
    (drf_exceptions.MethodNotAllowed, error_codes.METHOD_NOT_ALLOWED),
    (drf_exceptions.Throttled, error_codes.THROTTLED),
    (drf_exceptions.UnsupportedMediaType, error_codes.VALIDATION_ERROR),
    (drf_exceptions.ParseError, error_codes.VALIDATION_ERROR),
)


def hrms_exception_handler(exc, context):
    """
    Entry point registered as REST_FRAMEWORK["EXCEPTION_HANDLER"].

    Resolution order:
      1. APIError (and subclasses) raised deliberately by our own code.
      2. django.db IntegrityError / DatabaseError.
      3. django.core.exceptions.ValidationError (raised from model .full_clean()
         or manager methods, not caught by DRF serializers).
      4. Everything DRF's default handler already understands
         (ValidationError, AuthenticationFailed, PermissionDenied, NotFound,
         Throttled, MethodNotAllowed, ParseError, ...).
      5. Anything else -> unexpected 500, logged with a correlation id.
    """
    request = context.get("request")
    view = context.get("view")
    correlation_id = getattr(request, "correlation_id", None) or str(uuid.uuid4())

    # 1. Deliberate business errors -----------------------------------------
    if isinstance(exc, APIError):
        logger.warning(
            "APIError %s on %s: %s",
            exc.error_code, _view_name(view), exc.message,
            extra={"correlation_id": correlation_id, "details": exc.details},
        )
        return Response(
            _envelope(exc.message, exc.error_code, exc.details),
            status=exc.http_status,
        )

    # 2. Database-level integrity failures (unique constraint races,
    #    FK violations, check constraint violations, deadlocks, etc.) -------
    if isinstance(exc, IntegrityError):
        logger.error(
            "IntegrityError on %s: %s", _view_name(view), exc,
            extra={"correlation_id": correlation_id}, exc_info=True,
        )
        spec = error_codes.get_error_spec(error_codes.INTEGRITY_ERROR)
        return Response(
            _envelope(
                "This request conflicts with existing data (it may have already "
                "been submitted, or a related record was changed).",
                error_codes.INTEGRITY_ERROR,
                {"correlation_id": correlation_id},
            ),
            status=spec.http_status,
        )

    if isinstance(exc, DatabaseError):
        logger.error(
            "DatabaseError on %s: %s", _view_name(view), exc,
            extra={"correlation_id": correlation_id}, exc_info=True,
        )
        spec = error_codes.get_error_spec(error_codes.DATABASE_ERROR)
        return Response(
            _envelope(
                "A database error occurred while processing your request. "
                "Please try again shortly.",
                error_codes.DATABASE_ERROR,
                {"correlation_id": correlation_id},
            ),
            status=spec.http_status,
        )

    # 3. Django (non-DRF) ValidationError, e.g. from model.full_clean() -----
    if isinstance(exc, DjangoValidationError):
        details = exc.message_dict if hasattr(exc, "message_dict") else {"non_field_errors": exc.messages}
        return Response(
            _envelope("One or more fields are invalid.", error_codes.VALIDATION_ERROR, details),
            status=HTTPStatus.BAD_REQUEST,
        )

    # 4. Let DRF build its normal response first, then re-shape it ----------
    drf_response = drf_default_exception_handler(exc, context)

    if drf_response is not None:
        if isinstance(exc, drf_exceptions.ValidationError):
            details = _flatten_drf_validation_detail(exc.detail)
            body = _envelope("One or more fields are invalid.", error_codes.VALIDATION_ERROR, details)
            drf_response.data = body
            return drf_response

        error_code = error_codes.INTERNAL_SERVER_ERROR
        for exc_type, code in _EXCEPTION_CODE_MAP:
            if isinstance(exc, exc_type):
                error_code = code
                break

        message = str(getattr(exc, "detail", None) or exc)
        drf_response.data = _envelope(message, error_code, {})
        logger.warning(
            "%s (%s) on %s: %s",
            type(exc).__name__, error_code, _view_name(view), message,
            extra={"correlation_id": correlation_id},
        )
        return drf_response

    # 5. Truly unexpected exception -> generic 500, never leak internals ----
    logger.exception(
        "Unhandled exception on %s [correlation_id=%s]",
        _view_name(view), correlation_id,
    )
    spec = error_codes.get_error_spec(error_codes.INTERNAL_SERVER_ERROR)
    return Response(
        _envelope(
            "An unexpected error occurred. Our team has been notified.",
            error_codes.INTERNAL_SERVER_ERROR,
            {"correlation_id": correlation_id},
        ),
        status=spec.http_status,
    )


def _view_name(view) -> str:
    if view is None:
        return "<unknown view>"
    return f"{view.__class__.__module__}.{view.__class__.__name__}"
