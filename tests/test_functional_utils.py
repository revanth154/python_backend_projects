from datetime import date
from decimal import Decimal

import pytest

from hrms.utils.functional_utils import (
    active_employees,
    build_employee_filter,
    combine_audit_context,
    compute_prorated_salaries,
    dispatch_notification,
    find_first_rejected_index,
    normalize_employee_emails,
    number_payslip_lines,
    overdue_assets,
    pair_employees_with_managers,
    payslip_net_amounts,
    pending_leave_requests,
    sort_employees,
    top_earners,
)


def test_build_employee_filter():
    predicate = build_employee_filter(department="Eng", is_active=True)
    assert predicate({"department": "Eng", "is_active": True}) is True
    assert predicate({"department": "Eng", "is_active": False}) is False


def test_combine_audit_context_overrides():
    merged = combine_audit_context({"a": 1}, {"b": 2}, a=99)
    assert merged == {"a": 99, "b": 2}


def test_dispatch_notification():
    sent = dispatch_notification("email", "a@x.com", "b@x.com", subject="Hi")
    assert sent == ["email:a@x.com:Hi", "email:b@x.com:Hi"]


def test_sort_employees_by_hire_date():
    employees = [{"hire_date": "2022"}, {"hire_date": "2020"}]
    result = sort_employees(employees, key="hire_date")
    assert result[0]["hire_date"] == "2020"


def test_top_earners():
    payslips = [{"net_pay": 100}, {"net_pay": 500}, {"net_pay": 300}]
    result = top_earners(payslips, n=2)
    assert [p["net_pay"] for p in result] == [500, 300]


def test_payslip_net_amounts():
    payslips = [{"net_pay": Decimal("10")}, {"net_pay": Decimal("20")}]
    assert payslip_net_amounts(payslips) == [Decimal("10"), Decimal("20")]


def test_normalize_employee_emails():
    assert normalize_employee_emails([" A@X.com ", "B@Y.COM"]) == ["a@x.com", "b@y.com"]


def test_active_employees():
    employees = [{"status": "ACTIVE"}, {"status": "TERMINATED"}]
    assert active_employees(employees) == [{"status": "ACTIVE"}]


def test_pending_leave_requests():
    requests = [{"state": "SUBMITTED"}, {"state": "APPROVED"}]
    assert pending_leave_requests(requests) == [{"state": "SUBMITTED"}]


def test_overdue_assets():
    assets = [
        {"expected_return_on": date(2020, 1, 1), "status": "ASSIGNED"},
        {"expected_return_on": date(2099, 1, 1), "status": "ASSIGNED"},
    ]
    result = overdue_assets(assets, as_of=date(2026, 1, 1))
    assert len(result) == 1


def test_pair_employees_with_managers():
    result = pair_employees_with_managers(["e1", "e2"], ["m1", "m2"])
    assert result == [("e1", "m1"), ("e2", "m2")]


def test_compute_prorated_salaries():
    result = compute_prorated_salaries(
        [Decimal("1000"), Decimal("2000")], [Decimal("0.5"), Decimal("1")]
    )
    assert result == [Decimal("500.0"), Decimal("2000")]


def test_number_payslip_lines():
    assert number_payslip_lines(["Basic", "HRA"]) == ["1. Basic", "2. HRA"]


def test_find_first_rejected_index():
    assert find_first_rejected_index(["PENDING", "REJECTED", "PENDING"]) == 1
    assert find_first_rejected_index(["PENDING"]) is None
