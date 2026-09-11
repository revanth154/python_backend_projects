from datetime import date
from decimal import Decimal

import pytest

from hrms.dto import LeaveRequestDTO, LeaveType, PayslipDTO
from hrms.exceptions import AssetAlreadyAssignedError, EmployeeNotFoundError
from hrms.refactoring.after import (
    Employee,
    assign_asset,
    compute_net_salary,
    employees_in_departments,
    total_payroll_cost,
)


def test_leave_request_dto_requested_days():
    dto = LeaveRequestDTO(
        employee_id=1, leave_type=LeaveType.ANNUAL,
        start_date=date(2026, 1, 1), end_date=date(2026, 1, 5),
    )
    assert dto.requested_days == 5


def test_leave_request_dto_rejects_bad_range():
    with pytest.raises(ValueError):
        LeaveRequestDTO(
            employee_id=1, leave_type=LeaveType.ANNUAL,
            start_date=date(2026, 1, 5), end_date=date(2026, 1, 1),
        )


def test_payslip_dto_computes_net_pay():
    payslip = PayslipDTO(employee_id=1, period_start=date(2026, 1, 1), period_end=date(2026, 1, 31))
    payslip.add_earning("Basic", Decimal("1000"))
    payslip.add_deduction("Tax", Decimal("200"))
    assert payslip.net_pay == Decimal("800")


def test_compute_net_salary_full_time_with_tenure_bonus():
    emp = Employee(id=1, status="active", employment_type="full_time",
                    base_salary=Decimal("1000"), years_of_service=6)
    # 1000 * 1.10 = 1100, tax 20% = 220, net = 880
    assert compute_net_salary(emp) == Decimal("880.00")


def test_compute_net_salary_inactive_employee_is_zero():
    emp = Employee(id=1, status="terminated", employment_type="full_time", base_salary=Decimal("1000"))
    assert compute_net_salary(emp) == Decimal("0")


def test_compute_net_salary_none_is_zero():
    assert compute_net_salary(None) == Decimal("0")


def test_employees_in_departments():
    employees = [{"department_id": 1}, {"department_id": 2}, {"department_id": 3}]
    result = employees_in_departments(employees, [2, 3])
    assert result == [{"department_id": 2}, {"department_id": 3}]


class FakePayslipStore:
    def __init__(self, rows):
        self.rows = rows

    def iter_payslips_for_period(self, month, year):
        return (r for r in self.rows if r["month"] == month and r["year"] == year)


def test_total_payroll_cost_filters_by_period():
    store = FakePayslipStore([
        {"month": 1, "year": 2026, "net_pay": "100.00"},
        {"month": 2, "year": 2026, "net_pay": "999.00"},
        {"month": 1, "year": 2026, "net_pay": "50.00"},
    ])
    assert total_payroll_cost(store, month=1, year=2026) == Decimal("150.00")


class FakeAssetStore:
    def __init__(self, assets, employees):
        self.assets = assets
        self.employees = employees
        self.saved = None

    def get_asset(self, asset_id):
        return self.assets.get(asset_id)

    def get_employee(self, emp_id):
        return self.employees.get(emp_id)

    def save_asset(self, asset):
        self.saved = asset


def test_assign_asset_success():
    store = FakeAssetStore(
        assets={1: {"id": 1, "assigned_to": None}},
        employees={2: {"id": 2, "name": "Bob"}},
    )
    assign_asset(1, 2, store)
    assert store.saved["assigned_to"] == 2


def test_assign_asset_already_assigned_raises():
    store = FakeAssetStore(
        assets={1: {"id": 1, "assigned_to": 5}},
        employees={2: {"id": 2, "name": "Bob"}},
    )
    with pytest.raises(AssetAlreadyAssignedError):
        assign_asset(1, 2, store)


def test_assign_asset_missing_employee_raises():
    store = FakeAssetStore(
        assets={1: {"id": 1, "assigned_to": None}},
        employees={},
    )
    with pytest.raises(EmployeeNotFoundError):
        assign_asset(1, 2, store)
