"""
Fixture stubs referenced by test_concurrency.py / test_idempotency.py /
test_validation.py.

These tests are written against the REAL HRMS models (Employee,
LeaveApplication, LeaveBalance, PayrollPeriod, PayrollRun, Asset,
AssetAssignment) which don't exist in this standalone deliverable. Wire
each fixture below to the actual project's factories/model managers before
running the suite — the test bodies themselves don't need to change.

Example of what a wired-up fixture looks like:

    @pytest.fixture
    def leave_application(employee, leave_type):
        return LeaveApplication.objects.create(
            employee=employee, leave_type=leave_type,
            start_date=date(2026, 9, 1), end_date=date(2026, 9, 2),
            number_of_days=1, status="PENDING",
        )

    @pytest.fixture
    def manager_a_client(manager_a_user):
        client = APIClient()
        client.force_authenticate(user=manager_a_user)
        return client
"""

import pytest


@pytest.fixture
def api_client():
    from rest_framework.test import APIClient
    return APIClient()


# --- The rest are intentionally left as NotImplementedError placeholders so
# --- `pytest --collect-only` succeeds (imports resolve) but running a test
# --- without wiring it up fails loudly and specifically, rather than with a
# --- confusing AttributeError deep inside a view.

def _unwired(name):
    def _fixture():
        raise NotImplementedError(
            f"Fixture '{name}' is a stub — wire it to the real HRMS models "
            f"before running this test. See the module docstring."
        )
    return _fixture


for _name in [
    "auth_headers", "manager_auth_headers", "hr_admin_auth_headers",
    "employee_auth_headers", "expired_auth_headers",
    "manager_a_client", "manager_b_client", "hr_admin_a_client", "hr_admin_b_client",
    "employee_a_client", "employee_b_client",
    "leave_application", "leave_payload", "employee_payload",
    "payroll_period", "processed_payroll_period", "asset",
    "LeaveApplication", "PayrollRun", "AssetAssignment",
]:
    globals()[_name] = pytest.fixture(_unwired(_name))
