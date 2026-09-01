"""
Example integration: Payroll Processing hardened per
API_RELIABILITY_REPORT.md — Task 1, Task 3, Task 4.

Payroll is the highest-risk endpoint in the whole system: double-processing
means double salary payments. It gets BOTH layers of protection:
  1. Idempotency-Key (client-level dedup, survives retries/timeouts)
  2. select_for_update() row lock + status guard (server-level dedup, closes
     the gap where two different requests — no shared key — target the
     same payroll period at the same instant, e.g. two HR admins).
"""

from __future__ import annotations

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core import error_codes
from core.exceptions import ConflictError, NotFoundError
from core.idempotency import idempotent

# from payroll.models import PayrollPeriod, PayrollRun
# from payroll.services import compute_payroll_for_period
# from payroll.serializers import PayrollRunSerializer


class ProcessPayrollView(APIView):
    """
    POST /api/payroll/process/
    Body: {"payroll_period_id": 42}
    Header: Idempotency-Key: <client-generated-uuid>
    """
    permission_classes = [IsAuthenticated]  # + custom IsHRAdmin permission in real app

    @idempotent(scope="payroll.process", required=True)
    def post(self, request, *args, **kwargs):
        period_id = request.data.get("payroll_period_id")

        with transaction.atomic():
            try:
                # Row lock: the second concurrent "process payroll" request
                # for the SAME period (even without a shared Idempotency-Key,
                # e.g. two different HR admins both hit "Run Payroll") blocks
                # here until the first transaction commits its status change,
                # then sees PROCESSED/IN_PROGRESS and is rejected cleanly.
                period = PayrollPeriod.objects.select_for_update().get(pk=period_id)
            except PayrollPeriod.DoesNotExist:
                raise NotFoundError(error_codes.PAYROLL_PERIOD_NOT_FOUND, details={"payroll_period_id": period_id})

            if period.status == "PROCESSED":
                raise ConflictError(error_codes.PAYROLL_ALREADY_PROCESSED, details={"payroll_period_id": period_id})
            if period.status == "PROCESSING":
                raise ConflictError(error_codes.PAYROLL_IN_PROGRESS, details={"payroll_period_id": period_id})
            if period.status == "LOCKED":
                raise ConflictError(error_codes.PAYROLL_PERIOD_LOCKED, details={"payroll_period_id": period_id})

            period.status = "PROCESSING"
            period.save(update_fields=["status"])

        # Heavy computation deliberately happens OUTSIDE the row lock so we
        # don't hold a DB lock for the whole payroll run duration — only the
        # state transition itself needs to be atomic/serialized.
        try:
            payroll_run = compute_payroll_for_period(period)
        except Exception:
            PayrollPeriod.objects.filter(pk=period_id).update(status="FAILED")
            raise

        PayrollPeriod.objects.filter(pk=period_id).update(status="PROCESSED")

        return Response(
            {"success": True, "message": "Payroll processed successfully.",
             "data": PayrollRunSerializer(payroll_run).data},
            status=status.HTTP_201_CREATED,
        )
