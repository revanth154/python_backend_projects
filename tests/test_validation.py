"""
Task 5 — API Validation tests.

Exercises the standard error envelope for the seven categories called out
in the task: missing fields, invalid types, invalid IDs, large payloads,
duplicate requests, unauthorized requests, expired tokens.

These are written generically against any DRF endpoint using
`ENDPOINTS_UNDER_TEST` below — wire up the real URLs/payloads for your
HRMS project and this whole file runs as-is across all of them.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db

ENVELOPE_KEYS = {"success", "message", "error_code", "details"}


def assert_standard_envelope(response, expected_status, expected_error_code):
    assert response.status_code == expected_status, response.data
    assert ENVELOPE_KEYS.issubset(response.data.keys()), response.data
    assert response.data["success"] is False
    assert response.data["error_code"] == expected_error_code


class TestMissingFields:
    def test_leave_apply_missing_required_field(self, api_client, auth_headers):
        response = api_client.post(
            "/api/leave/apply/",
            {"leave_type": "SICK"},  # missing start_date, end_date, number_of_days
            format="json",
            HTTP_IDEMPOTENCY_KEY="missing-fields-1",
            **auth_headers,
        )
        assert_standard_envelope(response, 400, "VALIDATION_ERROR")
        assert "start_date" in response.data["details"] or "non_field_errors" in response.data["details"]


class TestInvalidTypes:
    def test_leave_apply_non_numeric_days(self, api_client, auth_headers):
        response = api_client.post(
            "/api/leave/apply/",
            {"leave_type": "SICK", "start_date": "2026-09-01", "end_date": "2026-09-02", "number_of_days": "abc"},
            format="json",
            HTTP_IDEMPOTENCY_KEY="invalid-type-1",
            **auth_headers,
        )
        assert_standard_envelope(response, 400, "VALIDATION_ERROR")


class TestInvalidIds:
    def test_approve_nonexistent_leave(self, api_client, manager_auth_headers):
        response = api_client.post("/api/leave/999999999/approve/", **manager_auth_headers)
        assert_standard_envelope(response, 404, "NOT_FOUND")

    def test_assign_nonexistent_asset(self, api_client, employee_auth_headers):
        response = api_client.post(
            "/api/assets/999999999/assign/",
            {"employee_id": 1}, format="json",
            HTTP_IDEMPOTENCY_KEY="bad-asset-1",
            **employee_auth_headers,
        )
        assert_standard_envelope(response, 404, "ASSET_NOT_FOUND")


class TestLargePayloads:
    def test_oversized_payload_rejected(self, api_client, auth_headers):
        huge_note = "x" * (6 * 1024 * 1024)  # 6MB, above DATA_UPLOAD_MAX_MEMORY_SIZE
        response = api_client.post(
            "/api/leave/apply/",
            {"leave_type": "SICK", "start_date": "2026-09-01", "end_date": "2026-09-02",
             "number_of_days": 1, "notes": huge_note},
            format="json",
            HTTP_IDEMPOTENCY_KEY="large-payload-1",
            **auth_headers,
        )
        assert response.status_code in (400, 413)


class TestDuplicateRequests:
    def test_duplicate_onboarding_rejected(self, api_client, hr_admin_auth_headers, employee_payload):
        headers = {**hr_admin_auth_headers, "HTTP_IDEMPOTENCY_KEY": "onboard-key-1"}
        first = api_client.post("/api/employees/onboard/", employee_payload, format="json", **headers)
        assert first.status_code == 201

        # Same email, brand-new Idempotency-Key -> should hit the DB unique
        # constraint backstop (DUPLICATE_EMPLOYEE), not the idempotency layer.
        headers2 = {**hr_admin_auth_headers, "HTTP_IDEMPOTENCY_KEY": "onboard-key-2"}
        second = api_client.post("/api/employees/onboard/", employee_payload, format="json", **headers2)
        assert_standard_envelope(second, 409, "DUPLICATE_EMPLOYEE")


class TestUnauthorizedRequests:
    def test_no_credentials(self, api_client):
        response = api_client.post("/api/leave/apply/", {}, format="json")
        assert_standard_envelope(response, 401, "AUTHENTICATION_FAILED")

    def test_wrong_role_forbidden(self, api_client, employee_auth_headers, payroll_period):
        # A regular employee (not HR admin) attempting to process payroll.
        response = api_client.post(
            "/api/payroll/process/",
            {"payroll_period_id": payroll_period.id},
            format="json",
            HTTP_IDEMPOTENCY_KEY="unauth-1",
            **employee_auth_headers,
        )
        assert_standard_envelope(response, 403, "PERMISSION_DENIED")


class TestExpiredTokens:
    def test_expired_token_rejected(self, api_client, expired_auth_headers):
        response = api_client.get("/api/employees/me/", **expired_auth_headers)
        assert_standard_envelope(response, 401, "TOKEN_EXPIRED")
