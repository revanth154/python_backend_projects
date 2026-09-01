"""
Idempotency protection for APIs where a duplicate request must not create a
duplicate business record: payroll processing, leave application, asset
assignment, employee onboarding, and anything payment-like.

Contract with clients
----------------------
Clients MUST send an `Idempotency-Key` header (a UUID or any opaque unique
string they generate once per logical operation, and resend unchanged on
retry — e.g. after a timeout or a 5xx). Example:

    POST /api/payroll/process/
    Idempotency-Key: 3f29c1de-...

Server-side guarantee
----------------------
For a given (scope, key):
  * First request              -> processed normally, response cached.
  * Retry, same key, same body -> the ORIGINAL cached response is replayed,
                                   status 200/201 as originally returned.
                                   No new business record is created.
  * Retry while still running  -> 409 CONFLICT / DUPLICATE_REQUEST — tells
                                   the client the first attempt is still in
                                   flight, don't spawn a third one.
  * Same key, DIFFERENT body   -> 409 CONFLICT / DUPLICATE_REQUEST — this is
                                   a client bug (reusing a key for a
                                   different logical operation) and is
                                   rejected rather than silently accepted.
  * No Idempotency-Key header  -> for endpoints marked `required=True`,
                                   rejected with VALIDATION_ERROR (these are
                                   the payment-like / irreversible ones).
                                   For `required=False`, processed normally
                                   without idempotency protection.

Concurrency safety
-------------------
The uniqueness of (scope, key) is enforced at the DATABASE level via the
IdempotencyKey.Meta.UniqueConstraint, not just in application code. Two
concurrent requests both attempting `get_or_create` will race on the INSERT;
the DB guarantees exactly one wins, and the loser's IntegrityError is caught
and turned into "in progress, please wait" or "here's the result" depending
on timing. This is what makes it safe even with multiple app server
processes/pods — no shared lock service required.

Usage
-----
    from core.idempotency import idempotent

    class ProcessPayrollView(APIView):
        @idempotent(scope="payroll.process", required=True)
        def post(self, request, *args, **kwargs):
            payroll_run = payroll_service.process(request.data)
            return Response({"success": True, "data": ...}, status=201)
"""

from __future__ import annotations

import functools
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.response import Response

from core import error_codes
from core.exceptions import IdempotencyConflictError, ValidationAPIError
from core.models import IdempotencyKey

DEFAULT_TTL_MINUTES = 60 * 24  # abandoned IN_PROGRESS keys expire after 24h
IDEMPOTENCY_HEADER = "Idempotency-Key"


def idempotent(scope: str, required: bool = True, ttl_minutes: int = DEFAULT_TTL_MINUTES):
    """
    Decorator for DRF view methods (post/put/patch) that must not be
    executed twice for the same logical operation.

    :param scope: logical operation name, unique across the API
                   (e.g. "payroll.process", "leave.apply", "asset.assign").
    :param required: if True, missing Idempotency-Key header is itself a
                      validation error (use for irreversible/payment-like
                      operations). If False, the method just runs normally
                      when no key is supplied.
    :param ttl_minutes: how long an abandoned IN_PROGRESS row blocks retries
                         before being considered stale and reclaimable.
    """

    def decorator(view_method):
        @functools.wraps(view_method)
        def wrapper(self, request, *args, **kwargs):
            key = request.headers.get(IDEMPOTENCY_HEADER) or request.META.get("HTTP_IDEMPOTENCY_KEY")

            if not key:
                if required:
                    raise ValidationAPIError(
                        error_codes.VALIDATION_ERROR,
                        message=f"The '{IDEMPOTENCY_HEADER}' header is required for this operation.",
                        details={"missing_header": IDEMPOTENCY_HEADER},
                    )
                return view_method(self, request, *args, **kwargs)

            fingerprint = IdempotencyKey.fingerprint(
                {"body": request.data, "user": getattr(request.user, "pk", None)}
            )
            user = request.user if getattr(request.user, "is_authenticated", False) else None

            record, created = _claim_key(scope, key, user, fingerprint, ttl_minutes)

            if not created:
                # An existing row for this (scope, key) already exists.
                if record.status == IdempotencyKey.STATUS_COMPLETED:
                    if record.request_fingerprint != fingerprint:
                        raise IdempotencyConflictError(
                            error_codes.DUPLICATE_REQUEST,
                            message=(
                                "This Idempotency-Key was already used for a request "
                                "with different data."
                            ),
                            details={"idempotency_key": key, "scope": scope},
                        )
                    # Exact replay: return the original response, do NOT re-run
                    # the business logic, do NOT touch the database again.
                    return Response(record.response_body, status=record.response_status)

                if record.status == IdempotencyKey.STATUS_IN_PROGRESS and not record.is_expired:
                    raise IdempotencyConflictError(
                        error_codes.DUPLICATE_REQUEST,
                        message=(
                            "A request with this Idempotency-Key is already being "
                            "processed. Please wait for it to complete."
                        ),
                        details={"idempotency_key": key, "scope": scope},
                    )

                # STATUS_FAILED, or an expired/abandoned IN_PROGRESS row:
                # reclaim it and let this request proceed.
                record.request_fingerprint = fingerprint
                record.status = IdempotencyKey.STATUS_IN_PROGRESS
                record.expires_at = timezone.now() + timedelta(minutes=ttl_minutes)
                record.save(update_fields=["request_fingerprint", "status", "expires_at", "updated_at"])

            # --- Actually run the business logic --------------------------
            try:
                response = view_method(self, request, *args, **kwargs)
            except Exception:
                IdempotencyKey.objects.filter(pk=record.pk).update(status=IdempotencyKey.STATUS_FAILED)
                raise

            IdempotencyKey.objects.filter(pk=record.pk).update(
                status=IdempotencyKey.STATUS_COMPLETED,
                response_status=response.status_code,
                response_body=response.data,
            )
            return response

        return wrapper

    return decorator


def _claim_key(scope, key, user, fingerprint, ttl_minutes):
    """Atomically create the IN_PROGRESS row, or fetch the existing one.
    Relies on the DB unique constraint to resolve races between concurrent
    requests carrying the same key — exactly one `create()` wins."""
    try:
        with transaction.atomic():
            record = IdempotencyKey.objects.create(
                scope=scope,
                key=key,
                user=user,
                request_fingerprint=fingerprint,
                status=IdempotencyKey.STATUS_IN_PROGRESS,
                expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
            )
        return record, True
    except IntegrityError:
        # Someone else (possibly a concurrent duplicate request) won the
        # race and already has a row for this (scope, key). Fetch it inside
        # its own transaction with a row lock so we read a consistent view
        # even if that other request is still mid-write.
        with transaction.atomic():
            record = IdempotencyKey.objects.select_for_update().get(scope=scope, key=key)
        return record, False
