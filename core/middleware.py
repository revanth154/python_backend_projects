"""
Request correlation-id middleware.

Attaches a unique id to every request (reusing X-Request-ID / X-Correlation-ID
if the caller already sent one, e.g. from an API gateway) so a single error
can be traced through application logs, the error envelope's `details`
block, and any downstream service calls.

Add to settings.py MIDDLEWARE, near the top (after SecurityMiddleware):

    MIDDLEWARE = [
        "django.middleware.security.SecurityMiddleware",
        "core.middleware.CorrelationIdMiddleware",
        ...
    ]
"""

from __future__ import annotations

import uuid

CORRELATION_HEADER_IN = "HTTP_X_CORRELATION_ID"
CORRELATION_HEADER_OUT = "X-Correlation-ID"


class CorrelationIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.correlation_id = request.META.get(CORRELATION_HEADER_IN) or str(uuid.uuid4())
        response = self.get_response(request)
        response[CORRELATION_HEADER_OUT] = request.correlation_id
        return response
