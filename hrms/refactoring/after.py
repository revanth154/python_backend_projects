"""
hrms.refactoring.after
========================

Refactored versions of the five functions in `before.py`. See
PYTHON_ADVANCED_REFACTORING.md for the full before/problem/refactoring/
after/performance write-up for each one.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Protocol, Set

from hrms.exceptions import (
    AssetAlreadyAssignedError,
    EmployeeNotFoundError,
    InsufficientLeaveBalanceError,
)

logger = logging.getLogger("hrms.services")


# ---------------------------------------------------------------------------
# 1. calc_salary -> compute_net_salary
# ---------------------------------------------------------------------------

TENURE_BONUS_TIERS = (
    (5, Decimal("1.10")),   # > 5 years: 10% bonus
    (2, Decimal("1.05")),   # > 2 years: 5% bonus
)
FLAT_TAX_RATE = Decimal("0.20")


@dataclass(frozen=True)
class Employee:
    id: int
    status: str
    employment_type: str  # "full_time" | "part_time"
    base_salary: Decimal = Decimal("0")
    years_of_service: int = 0
    hours_worked: Decimal = Decimal("0")
    hourly_rate: Decimal = Decimal("0")


def _tenure_multiplier(years_of_service: int) -> Decimal:
    for min_years, multiplier in TENURE_BONUS_TIERS:
        if years_of_service > min_years:
            return multiplier
    return Decimal("1.00")


def compute_net_salary(employee: Optional[Employee]) -> Decimal:
    """
    Compute an employee's net salary after tenure bonus and flat tax.

    Returns Decimal("0") for an inactive/missing employee (explicit,
    documented contract -- rather than silently falling through nested
    ifs to an implicit `None`/0 return, as the original did).
    """
    if employee is None or employee.status != "active":
        return Decimal("0")

    if employee.employment_type == "full_time":
        gross = employee.base_salary * _tenure_multiplier(employee.years_of_service)
    elif employee.employment_type == "part_time":
        gross = employee.hours_worked * employee.hourly_rate
    else:
        return Decimal("0")

    tax = gross * FLAT_TAX_RATE
    return gross - tax


# ---------------------------------------------------------------------------
# 2. find_matching_employees -> employees_in_departments
# ---------------------------------------------------------------------------

def employees_in_departments(
    employees: Iterable[Dict[str, Any]],
    department_ids: Iterable[int],
) -> List[Dict[str, Any]]:
    """
    Return employees whose department_id is in `department_ids`.

    Converting `department_ids` to a set turns the membership check
    into O(1) average, making the whole function O(n + m) instead of
    the original O(n * m) nested loop.
    """
    wanted: Set[int] = set(department_ids)
    return [emp for emp in employees if emp["department_id"] in wanted]


# ---------------------------------------------------------------------------
# 3. process_leave -> LeaveApprovalService.approve
# ---------------------------------------------------------------------------

class EmployeeStore(Protocol):
    def get_employee(self, emp_id: int) -> Optional[Dict[str, Any]]: ...
    def get_balance(self, emp_id: int, leave_type: str) -> int: ...
    def deduct_balance(self, emp_id: int, leave_type: str, days: int) -> None: ...
    def save_leave_request(self, emp_id: int, start: date, end: date, leave_type: str) -> None: ...


class Mailer(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


@dataclass(frozen=True)
class LeaveApprovalResult:
    employee_name: str
    days: int
    leave_type: str


class LeaveApprovalService:
    """
    Splits the original monolithic `process_leave` into: validation,
    balance-checking, persistence, and notification -- each easy to
    unit test in isolation (e.g. test balance logic without a real
    mailer, or test the email copy without touching the DB).
    """

    SUPPORTED_LEAVE_TYPES = ("annual", "sick")

    def __init__(self, db: EmployeeStore, mailer: Mailer) -> None:
        self.db = db
        self.mailer = mailer

    def _get_employee_or_raise(self, emp_id: int) -> Dict[str, Any]:
        employee = self.db.get_employee(emp_id)
        if employee is None:
            raise EmployeeNotFoundError(employee_id=emp_id)
        return employee

    def _check_balance_or_raise(self, emp_id: int, leave_type: str, days: int) -> None:
        balance = self.db.get_balance(emp_id, leave_type) if leave_type in self.SUPPORTED_LEAVE_TYPES else 0
        if days > balance:
            raise InsufficientLeaveBalanceError(
                employee_id=emp_id, requested_days=days, available_days=balance,
            )

    def _notify(self, employee: Dict[str, Any], start: date, end: date, leave_type: str, days: int) -> None:
        message = (
            f"Dear {employee['name']}, your leave from {start} to {end} "
            f"of type {leave_type} has been approved for {days} days."
        )
        self.mailer.send(employee["email"], "Leave Approved", message)

    def approve(
        self, emp_id: int, start: date, end: date, leave_type: str,
    ) -> LeaveApprovalResult:
        employee = self._get_employee_or_raise(emp_id)
        days = (end - start).days + 1
        self._check_balance_or_raise(emp_id, leave_type, days)

        self.db.deduct_balance(emp_id, leave_type, days)
        self.db.save_leave_request(emp_id, start, end, leave_type)
        self._notify(employee, start, end, leave_type, days)

        return LeaveApprovalResult(employee_name=employee["name"], days=days, leave_type=leave_type)


# ---------------------------------------------------------------------------
# 4. total_payroll_cost -> total_payroll_cost (generator/DB-filtered version)
# ---------------------------------------------------------------------------

class PayslipStore(Protocol):
    def iter_payslips_for_period(self, month: int, year: int) -> Iterable[Dict[str, Any]]: ...


def total_payroll_cost(db: PayslipStore, month: int, year: int) -> Decimal:
    """
    Sum net_pay for a given month/year without ever loading every
    payslip that has ever existed into memory.

    Requires the store to expose a period-filtered, ideally
    server-side-filtered (e.g. a Django QuerySet with `.filter(...)`)
    iterator -- `iter_payslips_for_period` -- rather than a
    `get_all_payslips()` that returns the whole table. `sum()` over a
    generator expression also avoids building an intermediate list of
    net_pay values.
    """
    payslips = db.iter_payslips_for_period(month, year)
    return sum((Decimal(str(p["net_pay"])) for p in payslips), Decimal("0"))


# ---------------------------------------------------------------------------
# 5. assign_asset -> assign_asset (typed, explicit exceptions, no bare except)
# ---------------------------------------------------------------------------

class AssetStore(Protocol):
    def get_asset(self, asset_id: int) -> Dict[str, Any]: ...
    def get_employee(self, emp_id: int) -> Dict[str, Any]: ...
    def save_asset(self, asset: Dict[str, Any]) -> None: ...


def assign_asset(asset_id: int, emp_id: int, db: AssetStore) -> None:
    """
    Assign an asset to an employee.

    Raises `AssetAlreadyAssignedError` / `EmployeeNotFoundError` instead
    of silently returning False for every possible failure mode
    (including, in the original, genuine bugs like a typo'd dict key --
    the bare `except:` hid those too). Logging replaces manual file
    I/O; use the standard `logging` module's handlers/rotation instead
    of hand-rolled `open(...).write(...)` calls.
    """
    asset = db.get_asset(asset_id)
    if asset is None:
        raise EmployeeNotFoundError(employee_id=emp_id, detail="Asset lookup failed")
    if asset.get("assigned_to") is not None:
        raise AssetAlreadyAssignedError(asset_id=asset_id, assigned_to=asset["assigned_to"])

    employee = db.get_employee(emp_id)  # validated even though not persisted below,
    if employee is None:                 # to fail fast on a bad emp_id.
        raise EmployeeNotFoundError(employee_id=emp_id)

    asset["assigned_to"] = emp_id
    db.save_asset(asset)
    logger.info("Asset %s assigned to employee %s.", asset_id, emp_id)


__all__ = [
    "Employee",
    "compute_net_salary",
    "employees_in_departments",
    "LeaveApprovalResult",
    "LeaveApprovalService",
    "total_payroll_cost",
    "assign_asset",
]
