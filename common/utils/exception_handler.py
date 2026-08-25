"""
Single DRF exception handler that turns any HRMSError raised by a service
into a consistent JSON error response. Wire this in settings.py:

    REST_FRAMEWORK = {
        "EXCEPTION_HANDLER": "common.utils.exception_handler.hrms_exception_handler",
        ...
    }

This is what lets views stay a thin "call service, return response" layer —
they don't need try/except blocks for every business-rule failure.
"""
from rest_framework.views import exception_handler as drf_default_handler
from rest_framework.response import Response
from common.exceptions import HRMSError


def hrms_exception_handler(exc, context):
    if isinstance(exc, HRMSError):
        return Response(
            {"error": exc.message, "detail": exc.context or None},
            status=exc.status_code,
        )
    return drf_default_handler(exc, context)
