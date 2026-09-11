"""
hrms.context_managers
======================

Custom context managers built with explicit __enter__ / __exit__
methods (as required by the task), plus a couple of @contextmanager
based ones for comparison.

Included:

    - PayrollProcessingLock   : guards a payroll run against concurrent
                                / duplicate processing, and guarantees
                                the run is marked "failed" instead of
                                left "in progress" if something blows up.
    - WorkflowTransaction     : wraps a workflow state transition in a
                                DB transaction + rollback-on-error, and
                                records the before/after state.
    - leave_balance_reservation (function-based, @contextmanager) :
                                temporarily reserves leave days and
                                releases them automatically on failure.
"""
from __future__ import annotations

import contextlib
import logging
import time
from dataclasses import dataclass
from typing import Any, Optional

from hrms.exceptions import InvalidWorkflowStateError, PayrollAlreadyProcessedError

logger = logging.getLogger("hrms.context_managers")


class PayrollProcessingLock:
    """
    Context manager that marks a payroll run as "PROCESSING" on entry
    and either "COMPLETED" or "FAILED" on exit, and refuses to enter at
    all if the run is already processed/locked by someone else.

    This is the kind of thing that's easy to get wrong with manual
    try/finally scattered across a service -- wrapping it in a context
    manager means every call site gets the same guarantees for free.

    Usage
    -----
        with PayrollProcessingLock(payroll_run) as run:
            run.compute_salaries()
            run.generate_payslips()
        # run.status is now "COMPLETED", or "FAILED" if an exception
        # was raised inside the block (and the exception still
        # propagates to the caller).
    """

    def __init__(self, payroll_run: Any) -> None:
        self.payroll_run = payroll_run
        self._started_at: Optional[float] = None

    def __enter__(self) -> Any:
        if getattr(self.payroll_run, "status", None) == "COMPLETED":
            raise PayrollAlreadyProcessedError(
                payroll_run_id=getattr(self.payroll_run, "id", None),
                processed_on=getattr(self.payroll_run, "processed_on", None),
            )
        if getattr(self.payroll_run, "status", None) == "PROCESSING":
            raise PayrollAlreadyProcessedError(
                payroll_run_id=getattr(self.payroll_run, "id", None),
                message="Payroll run is already being processed by another worker.",
            )

        self.payroll_run.status = "PROCESSING"
        self._started_at = time.perf_counter()
        logger.info(
            "Payroll run %s: processing started.",
            getattr(self.payroll_run, "id", None),
        )
        return self.payroll_run

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        elapsed = time.perf_counter() - (self._started_at or time.perf_counter())
        if exc_type is None:
            self.payroll_run.status = "COMPLETED"
            logger.info(
                "Payroll run %s: completed in %.2fs.",
                getattr(self.payroll_run, "id", None), elapsed,
            )
        else:
            self.payroll_run.status = "FAILED"
            logger.error(
                "Payroll run %s: failed after %.2fs (%s: %s).",
                getattr(self.payroll_run, "id", None), elapsed,
                exc_type.__name__, exc_val,
            )
        # Returning False (or None) means: do not swallow the
        # exception -- let it propagate after our cleanup runs.
        return False


@dataclass
class _TransitionRecord:
    from_state: str
    to_state: str
    committed: bool = False


class WorkflowTransaction:
    """
    Context manager for a single workflow state transition (e.g. an
    approval workflow: DRAFT -> SUBMITTED -> APPROVED). Validates the
    transition is allowed, applies it optimistically, and rolls the
    object's state back if the block raises.

    Usage
    -----
        with WorkflowTransaction(leave_request, to_state="APPROVED") as txn:
            leave_request.approved_by = manager
            leave_request.notify_employee()
        # txn.committed is True on success; on failure, leave_request.state
        # is restored to its original value and the exception propagates.
    """

    #: Map of allowed transitions; adapt per-model as needed, or inject
    #: a custom transitions map via the constructor.
    DEFAULT_TRANSITIONS = {
        "DRAFT": {"SUBMITTED", "CANCELLED"},
        "SUBMITTED": {"APPROVED", "REJECTED", "CANCELLED"},
        "APPROVED": {"COMPLETED", "CANCELLED"},
        "REJECTED": set(),
        "COMPLETED": set(),
        "CANCELLED": set(),
    }

    def __init__(
        self,
        obj: Any,
        to_state: str,
        *,
        state_attr: str = "state",
        transitions: Optional[dict] = None,
    ) -> None:
        self.obj = obj
        self.to_state = to_state
        self.state_attr = state_attr
        self.transitions = transitions or self.DEFAULT_TRANSITIONS
        self.record: Optional[_TransitionRecord] = None

    def __enter__(self) -> "WorkflowTransaction":
        current_state = getattr(self.obj, self.state_attr)
        allowed = self.transitions.get(current_state, set())
        if self.to_state not in allowed:
            raise InvalidWorkflowStateError(
                current_state=current_state,
                attempted_transition=self.to_state,
                allowed_transitions=allowed,
            )
        self.record = _TransitionRecord(from_state=current_state, to_state=self.to_state)
        setattr(self.obj, self.state_attr, self.to_state)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        assert self.record is not None
        if exc_type is None:
            self.record.committed = True
        else:
            # Roll the state back so a failed transition never leaves
            # the object silently stuck in the "to" state.
            setattr(self.obj, self.state_attr, self.record.from_state)
            logger.error(
                "Workflow transition %s -> %s rolled back due to %s: %s",
                self.record.from_state, self.record.to_state,
                exc_type.__name__, exc_val,
            )
        return False

    @property
    def committed(self) -> bool:
        return bool(self.record and self.record.committed)


@contextlib.contextmanager
def leave_balance_reservation(leave_balance: Any, days: float):
    """
    Function-based context manager (using @contextmanager) that
    reserves `days` from `leave_balance` for the duration of the block,
    and automatically releases the reservation if anything inside the
    block fails (e.g. notifying the manager fails after the balance
    was tentatively deducted).

    This is included alongside the two class-based managers above to
    demonstrate both styles; for anything with more than one
    "checkpoint" of state, the class-based `__enter__`/`__exit__` form
    is usually easier to read and extend.
    """
    leave_balance.reserved += days
    try:
        yield leave_balance
    except Exception:
        leave_balance.reserved -= days
        raise
    else:
        # On success, convert the reservation into a real deduction.
        leave_balance.reserved -= days
        leave_balance.available -= days


__all__ = [
    "PayrollProcessingLock",
    "WorkflowTransaction",
    "leave_balance_reservation",
]
