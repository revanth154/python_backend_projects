"""
hrms.dto
========

Dataclass-based DTOs (Data Transfer Objects) and configuration objects
used to move structured data between layers (view -> service -> repo)
without passing around loose dicts or long positional-argument lists.

Why dataclasses here instead of plain dicts:
    - Type-checked at the "edges" (mypy/pyright can catch typos in
      field names / wrong types before runtime).
    - Self-documenting: the shape of a "leave request" or "payroll
      run configuration" is defined once, in one place.
    - `frozen=True` gives us immutable value objects where mutation
      would be a bug (e.g. a computed payslip line item).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import List, Optional


class LeaveType(str, Enum):
    ANNUAL = "ANNUAL"
    SICK = "SICK"
    UNPAID = "UNPAID"
    MATERNITY = "MATERNITY"
    PATERNITY = "PATERNITY"


class EmploymentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    ON_LEAVE = "ON_LEAVE"
    SUSPENDED = "SUSPENDED"
    TERMINATED = "TERMINATED"


@dataclass(frozen=True)
class LeaveRequestDTO:
    """Immutable transfer object for a leave request coming from the API layer."""

    employee_id: int
    leave_type: LeaveType
    start_date: date
    end_date: date
    reason: str = ""

    @property
    def requested_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    def __post_init__(self) -> None:
        if self.end_date < self.start_date:
            # Dataclasses are otherwise "dumb" containers -- __post_init__
            # is the natural place for cheap, structural validation
            # (NOT business-rule validation, which belongs in the
            # service layer / validate_business_rules decorator).
            raise ValueError("end_date cannot be before start_date")


@dataclass(frozen=True)
class PayslipLineItem:
    """A single immutable line on a payslip (earning or deduction)."""

    label: str
    amount: Decimal
    is_deduction: bool = False

    @property
    def signed_amount(self) -> Decimal:
        return -self.amount if self.is_deduction else self.amount


@dataclass
class PayslipDTO:
    """
    Mutable during construction (line items are appended incrementally
    by the payroll service), read as a finished value object afterward.
    """

    employee_id: int
    period_start: date
    period_end: date
    line_items: List[PayslipLineItem] = field(default_factory=list)

    def add_earning(self, label: str, amount: Decimal) -> None:
        self.line_items.append(PayslipLineItem(label, amount, is_deduction=False))

    def add_deduction(self, label: str, amount: Decimal) -> None:
        self.line_items.append(PayslipLineItem(label, amount, is_deduction=True))

    @property
    def gross_pay(self) -> Decimal:
        return sum((li.amount for li in self.line_items if not li.is_deduction), Decimal("0"))

    @property
    def total_deductions(self) -> Decimal:
        return sum((li.amount for li in self.line_items if li.is_deduction), Decimal("0"))

    @property
    def net_pay(self) -> Decimal:
        return self.gross_pay - self.total_deductions


@dataclass(frozen=True)
class PayrollRunConfig:
    """
    Configuration object for a payroll run -- the kind of thing that
    used to be five positional booleans/ints on a service method
    signature. Grouping it as a dataclass makes call sites self
    documenting and safe to extend without breaking existing callers.
    """

    period_start: date
    period_end: date
    include_bonuses: bool = True
    include_overtime: bool = True
    tax_country_code: str = "IN"
    dry_run: bool = False


@dataclass(frozen=True)
class AssetAssignmentDTO:
    asset_id: int
    employee_id: int
    assigned_on: date
    expected_return_on: Optional[date] = None
    notes: str = ""


__all__ = [
    "LeaveType",
    "EmploymentStatus",
    "LeaveRequestDTO",
    "PayslipLineItem",
    "PayslipDTO",
    "PayrollRunConfig",
    "AssetAssignmentDTO",
]
