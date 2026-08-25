"""
Base service class.

A "service" owns a single business use-case end to end: it validates inputs
(via validators), reads/writes data (via the query/repository layer), applies
business rules, and returns plain Python objects or model instances — never
HttpResponse or DRF Response objects. Services know nothing about HTTP.

Conventions:
- One public method per use case, named as a verb phrase: `apply_leave`,
  `approve_leave`, `run_payroll_for_period`.
- Services may call other services (composition), but a service must never
  import from views.py or serializers.py — that would invert the dependency
  direction the architecture is built on.
- Multi-step writes wrap themselves in `transaction.atomic()` (see
  `atomic_operation` below) so a failure midway never leaves partial state.
"""
from contextlib import contextmanager
from django.db import transaction


class BaseService:
    """Optional convenience base. Services aren't required to subclass this —
    it exists for shared helpers (actor tracking, atomic wrapper, audit hook)."""

    def __init__(self, actor=None):
        # `actor` is the User performing the action — used for audit trails
        # and permission checks, threaded explicitly instead of pulled from
        # thread-locals so services stay testable outside request context.
        self.actor = actor

    @staticmethod
    @contextmanager
    def atomic_operation():
        """Wrap a multi-step write in a transaction with select_for_update-friendly
        semantics. Use as: `with self.atomic_operation(): ...`"""
        with transaction.atomic():
            yield
