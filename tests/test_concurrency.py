"""
Task 4 — Concurrency Testing.

These tests fire two real, concurrent HTTP-level requests (via Django's
test client, each in its own thread with its own DB connection) at the
same resource, and assert that exactly one succeeds and the other gets a
clean, typed conflict error — never a duplicate business record and never
a raw 500.

Run with:
    pytest tests/test_concurrency.py -v

Note: SQLite's default locking makes true concurrency awkward; run these
against Postgres/MySQL (the real HRMS production DB engine) for a
meaningful result. `pytest-django`'s `transactional_db` fixture is used so
each thread gets a committed view of the other's changes, matching
production behavior instead of the wrapped-rollback default.
"""

from __future__ import annotations

import threading

import pytest
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db(transaction=True)


def _run_in_thread(fn, *args, **kwargs):
    result = {}

    def target():
        result["response"] = fn(*args, **kwargs)

    thread = threading.Thread(target=target)
    return thread, result


class TestDoubleLeaveApproval:
    """Two managers approve the same leave request at (as close to) the
    same instant as a test can arrange. Expected: exactly one 200, exactly
    one 409 LEAVE_ALREADY_APPROVED."""

    def test_only_one_approval_succeeds(self, leave_application, manager_a_client, manager_b_client):
        url = f"/api/leave/{leave_application.id}/approve/"

        barrier = threading.Barrier(2)

        def approve(client):
            barrier.wait()  # synchronize both threads to fire together
            return client.post(url)

        thread_a, result_a = _run_in_thread(approve, manager_a_client)
        thread_b, result_b = _run_in_thread(approve, manager_b_client)

        thread_a.start()
        thread_b.start()
        thread_a.join()
        thread_b.join()

        statuses = {result_a["response"].status_code, result_b["response"].status_code}
        assert statuses == {200, 409}, f"Expected exactly one success and one conflict, got {statuses}"

        conflict_response = result_a["response"] if result_a["response"].status_code == 409 else result_b["response"]
        assert conflict_response.data["error_code"] == "LEAVE_ALREADY_APPROVED"

        leave_application.refresh_from_db()
        assert leave_application.status == "APPROVED"  # exactly one final state, no corruption


class TestConcurrentPayrollProcessing:
    """Two HR admins click 'Run Payroll' for the same period simultaneously.
    Expected: payroll is computed exactly once; no duplicate PayrollRun,
    no duplicate salary disbursement records."""

    def test_only_one_payroll_run_created(self, payroll_period, hr_admin_a_client, hr_admin_b_client, PayrollRun):
        url = "/api/payroll/process/"
        body = {"payroll_period_id": payroll_period.id}
        # Same Idempotency-Key on purpose here would collapse this into the
        # idempotency test below; use DIFFERENT keys to specifically exercise
        # the server-side select_for_update() guard instead.
        headers_a = {"HTTP_IDEMPOTENCY_KEY": "admin-a-key-1"}
        headers_b = {"HTTP_IDEMPOTENCY_KEY": "admin-b-key-1"}

        barrier = threading.Barrier(2)

        def process(client, headers):
            barrier.wait()
            return client.post(url, body, format="json", **headers)

        thread_a, result_a = _run_in_thread(process, hr_admin_a_client, headers_a)
        thread_b, result_b = _run_in_thread(process, hr_admin_b_client, headers_b)

        thread_a.start()
        thread_b.start()
        thread_a.join()
        thread_b.join()

        statuses = sorted([result_a["response"].status_code, result_b["response"].status_code])
        assert statuses == [201, 409]

        assert PayrollRun.objects.filter(payroll_period=payroll_period).count() == 1


class TestConcurrentAssetReservation:
    """Two employees try to reserve/be-assigned the same laptop at once.
    Expected: exactly one AssetAssignment row, the loser gets
    ASSET_ALREADY_ASSIGNED."""

    def test_only_one_assignment_succeeds(self, asset, employee_a_client, employee_b_client, AssetAssignment):
        url = f"/api/assets/{asset.id}/assign/"

        barrier = threading.Barrier(2)

        def assign(client, employee_id):
            barrier.wait()
            return client.post(
                url, {"employee_id": employee_id}, format="json",
                HTTP_IDEMPOTENCY_KEY=f"reserve-{employee_id}",
            )

        thread_a, result_a = _run_in_thread(assign, employee_a_client, 201)
        thread_b, result_b = _run_in_thread(assign, employee_b_client, 202)

        thread_a.start()
        thread_b.start()
        thread_a.join()
        thread_b.join()

        statuses = sorted([result_a["response"].status_code, result_b["response"].status_code])
        assert statuses == [201, 409]
        assert AssetAssignment.objects.filter(asset=asset).count() == 1
