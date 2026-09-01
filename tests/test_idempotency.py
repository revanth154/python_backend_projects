"""
Task 3 — Idempotency unit tests (single-threaded, no DB race needed —
test_concurrency.py covers the multi-thread race condition separately).
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


class TestLeaveApplyIdempotency:
    def test_missing_idempotency_key_rejected(self, api_client, auth_headers, leave_payload):
        response = api_client.post("/api/leave/apply/", leave_payload, format="json", **auth_headers)
        assert response.status_code == 400
        assert response.data["error_code"] == "VALIDATION_ERROR"

    def test_retry_same_key_same_body_returns_cached_response_no_duplicate(
        self, api_client, auth_headers, leave_payload, LeaveApplication
    ):
        headers = {**auth_headers, "HTTP_IDEMPOTENCY_KEY": "leave-key-abc"}

        first = api_client.post("/api/leave/apply/", leave_payload, format="json", **headers)
        assert first.status_code == 201

        second = api_client.post("/api/leave/apply/", leave_payload, format="json", **headers)
        assert second.status_code == 201
        assert second.data == first.data  # exact replay

        assert LeaveApplication.objects.count() == 1  # NOT 2

    def test_retry_same_key_different_body_is_rejected(self, api_client, auth_headers, leave_payload):
        headers = {**auth_headers, "HTTP_IDEMPOTENCY_KEY": "leave-key-xyz"}

        first = api_client.post("/api/leave/apply/", leave_payload, format="json", **headers)
        assert first.status_code == 201

        mutated_payload = {**leave_payload, "number_of_days": leave_payload["number_of_days"] + 5}
        second = api_client.post("/api/leave/apply/", mutated_payload, format="json", **headers)
        assert second.status_code == 409
        assert second.data["error_code"] == "DUPLICATE_REQUEST"


class TestPayrollProcessIdempotency:
    def test_double_submit_same_key_processes_once(
        self, api_client, hr_admin_auth_headers, payroll_period, PayrollRun
    ):
        headers = {**hr_admin_auth_headers, "HTTP_IDEMPOTENCY_KEY": "payroll-key-1"}
        body = {"payroll_period_id": payroll_period.id}

        first = api_client.post("/api/payroll/process/", body, format="json", **headers)
        second = api_client.post("/api/payroll/process/", body, format="json", **headers)

        assert first.status_code == 201
        assert second.status_code == 201
        assert second.data == first.data
        assert PayrollRun.objects.filter(payroll_period=payroll_period).count() == 1

    def test_already_processed_period_returns_conflict(
        self, api_client, hr_admin_auth_headers, processed_payroll_period
    ):
        headers = {**hr_admin_auth_headers, "HTTP_IDEMPOTENCY_KEY": "payroll-key-2"}
        body = {"payroll_period_id": processed_payroll_period.id}

        response = api_client.post("/api/payroll/process/", body, format="json", **headers)
        assert response.status_code == 409
        assert response.data["error_code"] == "PAYROLL_ALREADY_PROCESSED"


class TestAssetAssignIdempotency:
    def test_double_submit_same_key_assigns_once(
        self, api_client, employee_auth_headers, asset, AssetAssignment
    ):
        headers = {**employee_auth_headers, "HTTP_IDEMPOTENCY_KEY": "asset-key-1"}
        body = {"employee_id": 101}

        first = api_client.post(f"/api/assets/{asset.id}/assign/", body, format="json", **headers)
        second = api_client.post(f"/api/assets/{asset.id}/assign/", body, format="json", **headers)

        assert first.status_code == 201
        assert second.status_code == 201
        assert AssetAssignment.objects.filter(asset=asset).count() == 1
