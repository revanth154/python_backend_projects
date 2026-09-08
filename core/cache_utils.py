"""
core/cache_utils.py
====================

Central caching layer for the HR API. Every cached view in this project
goes through the helpers here instead of calling django.core.cache
directly, for three reasons:

1.  Task 5 (Cache Failure Handling) — cache_get / cache_set / cache_delete
    never let a Redis outage, timeout, or corrupted payload break the API.
    They log the failure and transparently signal the caller to fall back
    to PostgreSQL.

2.  Task 6 (Avoid Incorrect Caching) — CacheGuard blocks any attempt to
    cache a key or payload that looks like it contains sensitive fields
    (salary, bank details, passwords, personal documents, permissions),
    even if a developer forgets and calls cache_set() on it by mistake.

3.  Task 3 (Cache Invalidation) — a small tag-based registry lets a view
    declare "this cache key depends on Employee <id>" so that when an
    Employee is updated, every dependent key can be invalidated in one
    call instead of hunting down key names all over the codebase.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from django.core.cache import caches

logger = logging.getLogger("core.cache_utils")

# ---------------------------------------------------------------------------
# Task 6 — Sensitive data guard
# ---------------------------------------------------------------------------
# Any cache key or dict payload containing these substrings is refused.
# This is a defence-in-depth safety net on top of "just don't cache it" —
# see employees/views.py where salary/bank/document endpoints simply never
# call the cache layer at all.
SENSITIVE_CACHE_KEYWORDS = (
    "salary",
    "ctc",
    "bank_account",
    "bank_details",
    "account_number",
    "ifsc",
    "password",
    "password_hash",
    "otp",
    "ssn",
    "aadhaar",
    "pan_number",
    "passport",
    "personal_document",
    "document_upload",
    "permission",
    "role_grant",
    "payroll_detail",
)


class SensitiveDataCacheError(Exception):
    """Raised when code attempts to cache data classified as sensitive."""


class CacheGuard:
    """Static helpers that refuse to cache sensitive keys/payloads."""

    @staticmethod
    def _contains_sensitive_keyword(text: str) -> str | None:
        lowered = text.lower()
        for keyword in SENSITIVE_CACHE_KEYWORDS:
            if keyword in lowered:
                return keyword
        return None

    @classmethod
    def assert_key_is_safe(cls, key: str) -> None:
        hit = cls._contains_sensitive_keyword(key)
        if hit:
            raise SensitiveDataCacheError(
                f"Refusing to cache key '{key}': looks sensitive (matched '{hit}')."
            )

    @classmethod
    def assert_payload_is_safe(cls, payload: Any) -> None:
        """Recursively scan dict/list payloads for sensitive field names."""
        if isinstance(payload, dict):
            for field_name, value in payload.items():
                hit = cls._contains_sensitive_keyword(str(field_name))
                if hit:
                    raise SensitiveDataCacheError(
                        f"Refusing to cache payload: field '{field_name}' looks "
                        f"sensitive (matched '{hit}')."
                    )
                cls.assert_payload_is_safe(value)
        elif isinstance(payload, (list, tuple)):
            for item in payload:
                cls.assert_payload_is_safe(item)


# ---------------------------------------------------------------------------
# Task 2 — Cache Set / Get / Delete / Expiry, with Task 5 fault tolerance
# ---------------------------------------------------------------------------
_MISS = object()


def cache_get(key: str, alias: str = "default") -> Any:
    """
    Safe cache GET.

    Returns the cached value, or _MISS sentinel on:
      - real cache miss
      - cache backend unavailable (connection error / timeout)
      - corrupted / unpicklable cached payload

    Callers should treat any of these identically: fall back to PostgreSQL.
    """
    try:
        cache = caches[alias]
        value = cache.get(key, _MISS)
        if value is _MISS:
            logger.info("CACHE MISS key=%s alias=%s", key, alias)
        else:
            logger.info("CACHE HIT key=%s alias=%s", key, alias)
        return value
    except Exception as exc:  # noqa: BLE001 - deliberately broad: cache must never break the API
        logger.warning("CACHE GET FAILED key=%s alias=%s error=%s", key, alias, exc)
        return _MISS


def cache_set(key: str, value: Any, timeout: int, alias: str = "default") -> bool:
    """
    Safe cache SET with an explicit required expiry (Task 2 — Cache Expiry).
    Blocks sensitive payloads (Task 6). Never raises on backend failure.
    """
    CacheGuard.assert_key_is_safe(key)
    CacheGuard.assert_payload_is_safe(value)
    try:
        cache = caches[alias]
        cache.set(key, value, timeout=timeout)
        logger.info("CACHE SET key=%s alias=%s ttl=%ss", key, alias, timeout)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("CACHE SET FAILED key=%s alias=%s error=%s", key, alias, exc)
        return False


def cache_delete(key: str, alias: str = "default") -> bool:
    """Safe cache DELETE, used for invalidation (Task 3)."""
    try:
        cache = caches[alias]
        cache.delete(key)
        logger.info("CACHE DELETE key=%s alias=%s", key, alias)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("CACHE DELETE FAILED key=%s alias=%s error=%s", key, alias, exc)
        return False


def cache_delete_many(keys: Iterable[str], alias: str = "default") -> None:
    for key in keys:
        cache_delete(key, alias=alias)


def get_or_set_with_fallback(
    key: str,
    db_loader: Callable[[], Any],
    timeout: int,
    alias: str = "default",
) -> tuple[Any, str]:
    """
    The standard read-through pattern used by every cached view:

        data, source = get_or_set_with_fallback(
            key="dept:list:v1",
            db_loader=lambda: list(Department.objects.values(...)),
            timeout=60 * 60,
        )

    Returns (data, source) where source is one of:
        "cache_hit"    -> served from cache
        "cache_miss"   -> cache empty, loaded from DB and cached
        "cache_error"  -> cache backend failed, loaded from DB, cache
                           write attempted (Task 5)
    """
    cached = cache_get(key, alias=alias)
    if cached is not _MISS:
        return cached, "cache_hit"

    # Determine whether the miss was a real miss or a backend failure so the
    # performance report / hit-miss stats can distinguish them (Task 4/5).
    source = "cache_miss"
    try:
        caches[alias].get(key)
    except Exception:  # noqa: BLE001
        source = "cache_error"

    fresh_data = db_loader()
    cache_set(key, fresh_data, timeout=timeout, alias=alias)
    return fresh_data, source


# ---------------------------------------------------------------------------
# Task 3 — Tag-based invalidation registry
# ---------------------------------------------------------------------------
@dataclass
class InvalidationRegistry:
    """
    Maps a logical "tag" (e.g. "employee:42", "department:list") to the set
    of concrete cache keys that depend on it. Views register their key
    against the tags it depends on when they populate the cache; signal
    handlers then call invalidate_tag() and every dependent key is purged.
    """

    _tag_to_keys: dict[str, set[str]] = field(default_factory=dict)

    def register(self, tag: str, key: str) -> None:
        self._tag_to_keys.setdefault(tag, set()).add(key)

    def invalidate_tag(self, tag: str, alias: str = "default") -> list[str]:
        keys = self._tag_to_keys.pop(tag, set())
        cache_delete_many(keys, alias=alias)
        return list(keys)


# Two registries mirroring the two cache aliases in settings.py.
default_registry = InvalidationRegistry()
stats_registry = InvalidationRegistry()


# ---------------------------------------------------------------------------
# Small timing helper used by the benchmark management command (Task 4)
# ---------------------------------------------------------------------------
class Timer:
    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
