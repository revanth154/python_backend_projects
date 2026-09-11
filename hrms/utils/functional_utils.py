"""
hrms.utils.functional_utils
============================

Practical applications of *args, **kwargs, lambda, map(), filter(),
zip(), and enumerate() inside real HRMS utility functions.

Each function below is annotated with which construct it demonstrates
and, more importantly, WHY it's the right tool for that job (as
opposed to using it just to tick a box).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, Callable, Dict, Iterable, Iterator, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# *args / **kwargs
# ---------------------------------------------------------------------------

def build_employee_filter(**criteria: Any) -> Callable[[Dict[str, Any]], bool]:
    """
    Build a predicate function from arbitrary keyword filter criteria,
    e.g. build_employee_filter(department="Engineering", is_active=True).

    **kwargs is the right tool here because the set of filterable
    fields on "employee" grows over time (new fields get added to the
    model) and we don't want to keep editing this function's signature
    every time that happens.
    """

    def predicate(employee: Dict[str, Any]) -> bool:
        return all(employee.get(key) == value for key, value in criteria.items())

    return predicate


def combine_audit_context(*sources: Dict[str, Any], **overrides: Any) -> Dict[str, Any]:
    """
    Merge any number of audit-context dicts (e.g. request context,
    view context, service context) into one, with explicit keyword
    overrides taking precedence.

    *args lets callers pass a variable number of context dicts
    (some call sites have 1, some have 3) without an artificial list
    wrapper; **kwargs lets the caller cleanly override individual keys
    inline: combine_audit_context(req_ctx, view_ctx, action="APPROVE").
    """
    merged: Dict[str, Any] = {}
    for source in sources:
        merged.update(source)
    merged.update(overrides)
    return merged


def dispatch_notification(channel: str, *recipients: str, **payload: Any) -> List[str]:
    """
    Send the same notification payload to any number of recipients on
    a given channel. Returns the list of recipients notified (stand-in
    for real send logic).
    """
    sent: List[str] = []
    for recipient in recipients:
        # In production this would call an email/SMS/push provider.
        sent.append(f"{channel}:{recipient}:{payload.get('subject', '')}")
    return sent


# ---------------------------------------------------------------------------
# lambda
# ---------------------------------------------------------------------------

#: Small, throwaway key/sort functions are exactly what lambda is for --
#: promoting these to `def` would add noise without adding clarity.
by_hire_date = lambda employee: employee["hire_date"]
by_full_name = lambda employee: (employee["last_name"], employee["first_name"])

def sort_employees(employees: List[Dict[str, Any]], *, key: str = "hire_date") -> List[Dict[str, Any]]:
    """Sort employees by a named field, using a lambda for the key function."""
    return sorted(employees, key=lambda emp: emp.get(key))


def top_earners(payslips: List[Dict[str, Any]], n: int = 5) -> List[Dict[str, Any]]:
    """Return the n highest net-pay payslips, using lambda for the sort key."""
    return sorted(payslips, key=lambda p: p["net_pay"], reverse=True)[:n]


# ---------------------------------------------------------------------------
# map()
# ---------------------------------------------------------------------------

def payslip_net_amounts(payslips: Iterable[Dict[str, Any]]) -> List[Decimal]:
    """
    Extract just the net_pay figure from a batch of payslips.

    map() communicates "transform every element the same way" more
    directly than a manual for-loop + append when the transformation
    is a single expression.
    """
    return list(map(lambda p: p["net_pay"], payslips))


def normalize_employee_emails(emails: Iterable[str]) -> List[str]:
    """Lowercase + strip a batch of emails before storing/comparing them."""
    return list(map(str.strip, map(str.lower, emails)))


# ---------------------------------------------------------------------------
# filter()
# ---------------------------------------------------------------------------

def active_employees(employees: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return only employees whose status is ACTIVE."""
    return list(filter(lambda e: e.get("status") == "ACTIVE", employees))


def pending_leave_requests(requests: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return only leave requests still awaiting a decision."""
    return list(filter(lambda r: r.get("state") == "SUBMITTED", requests))


def overdue_assets(assets: Iterable[Dict[str, Any]], as_of: date) -> List[Dict[str, Any]]:
    """Return assets whose expected_return_on date has passed and are still assigned."""
    return list(
        filter(
            lambda a: a.get("expected_return_on") is not None
            and a["expected_return_on"] < as_of
            and a.get("status") == "ASSIGNED",
            assets,
        )
    )


# ---------------------------------------------------------------------------
# zip()
# ---------------------------------------------------------------------------

def pair_employees_with_managers(
    employees: Sequence[Dict[str, Any]],
    managers: Sequence[Dict[str, Any]],
) -> List[Tuple[Dict[str, Any], Dict[str, Any]]]:
    """
    Pair up two equal-length, already-aligned sequences (e.g. employees
    and their newly assigned managers from a bulk-reassignment import).

    zip() avoids an off-by-one-prone manual index loop, and naturally
    stops at the shorter sequence, which acts as a cheap safety net if
    the two lists are (unexpectedly) not the same length.
    """
    return list(zip(employees, managers))


def compute_prorated_salaries(
    base_salaries: Sequence[Decimal],
    proration_factors: Sequence[Decimal],
) -> List[Decimal]:
    """
    Multiply each employee's base salary by their individual proration
    factor (e.g. for employees who joined mid-month). zip() lines the
    two parallel lists up element-by-element.
    """
    return [base * factor for base, factor in zip(base_salaries, proration_factors)]


# ---------------------------------------------------------------------------
# enumerate()
# ---------------------------------------------------------------------------

def number_payslip_lines(line_labels: Sequence[str]) -> List[str]:
    """
    Produce human-readable, 1-indexed payslip line labels
    ("1. Basic Pay", "2. HRA", ...).

    enumerate(..., start=1) avoids the classic `i = 0; ... i += 1`
    dance and makes the intent (index + item, together) explicit.
    """
    return [f"{idx}. {label}" for idx, label in enumerate(line_labels, start=1)]


def find_first_rejected_index(states: Sequence[str]) -> int | None:
    """
    Return the index of the first "REJECTED" state in a sequence of
    workflow states (e.g. multi-level approval chain), or None.
    """
    for index, state in enumerate(states):
        if state == "REJECTED":
            return index
    return None


__all__ = [
    "build_employee_filter",
    "combine_audit_context",
    "dispatch_notification",
    "sort_employees",
    "top_earners",
    "payslip_net_amounts",
    "normalize_employee_emails",
    "active_employees",
    "pending_leave_requests",
    "overdue_assets",
    "pair_employees_with_managers",
    "compute_prorated_salaries",
    "number_payslip_lines",
    "find_first_rejected_index",
]
