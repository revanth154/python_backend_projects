from __future__ import annotations

import hashlib

from django.conf import settings
from django.db import models
from django.utils import timezone


class IdempotencyKey(models.Model):
    """
    Persisted record of a client-supplied Idempotency-Key for a given
    (user, endpoint) pair.

    Lifecycle:
        IN_PROGRESS  -> created the instant a request with a fresh key
                         starts processing, inside the same DB transaction
                         that will create the business record.
        COMPLETED    -> processing finished; response_body/response_status
                         are cached and replayed verbatim on retry.
        FAILED       -> processing raised; the key is released so a retry
                         with the same key is allowed to try again.

    A unique constraint on (scope, key) is what actually prevents two
    concurrent requests from both proceeding — the second INSERT blocks/
    fails and that failure is what the idempotency decorator turns into
    either "wait, this is in progress" or "here's the cached response".
    """

    STATUS_IN_PROGRESS = "IN_PROGRESS"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_CHOICES = (
        (STATUS_IN_PROGRESS, "In progress"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
    )

    # "scope" is the logical operation name, e.g. "payroll.process",
    # "leave.apply", "asset.assign" — keeps keys from colliding across
    # unrelated endpoints even if a client reuses a key string.
    scope = models.CharField(max_length=100, db_index=True)
    key = models.CharField(max_length=255, db_index=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="idempotency_keys",
    )

    # SHA-256 of the normalized request body. If a client reuses the same
    # Idempotency-Key with a *different* payload, that's a client bug —
    # we reject it rather than silently replaying the wrong response.
    request_fingerprint = models.CharField(max_length=64)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_IN_PROGRESS)

    response_status = models.PositiveSmallIntegerField(null=True, blank=True)
    response_body = models.JSONField(null=True, blank=True)

    # Points at the business record created by this operation (payroll run
    # id, leave application id, asset assignment id, ...) for audit trails.
    result_object_type = models.CharField(max_length=100, blank=True)
    result_object_id = models.CharField(max_length=64, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # In-progress keys older than this are considered abandoned (e.g. the
    # worker crashed mid-request) and are allowed to be retried.
    expires_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["scope", "key"], name="uniq_idempotency_scope_key"),
        ]
        indexes = [
            models.Index(fields=["scope", "key", "status"]),
        ]

    def __str__(self):
        return f"{self.scope}:{self.key} ({self.status})"

    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    @staticmethod
    def fingerprint(payload: dict) -> str:
        import json
        normalized = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
