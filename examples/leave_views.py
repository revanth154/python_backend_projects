"""
Example integration: Leave Management endpoints hardened per
API_RELIABILITY_REPORT.md — Task 1 (exception handling), Task 3
(idempotency), Task 4 (concurrency safety for double-approval).

These are illustrative; adapt model/serializer names to the real HRMS app.
"""

from __future__ import annotations

from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core import error_codes
from core.exceptions import ConflictError, NotFoundError, UnprocessableEntityError
from core.idempotency import idempotent

# from leave.models import LeaveApplication, LeaveBalance
# from leave.serializers import LeaveApplicationSerializer


class ApplyLeaveView(APIView):
    """
    POST /api/leave/apply/
    Header: Idempotency-Key: <client-generated-uuid>

    Duplicate-submit protection: if the user double-clicks "Submit" or the
    mobile app retries after a timeout, the SAME leave application is
    returned both times — never two rows.
    """
    permission_classes = [IsAuthenticated]

    @idempotent(scope="leave.apply", required=True)
    def post(self, request, *args, **kwargs):
        serializer = LeaveApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)  # -> VALIDATION_ERROR via global handler
        data = serializer.validated_data

        with transaction.atomic():
            # Lock the employee's leave balance row so two simultaneous
            # applications can't both read "5 days available" and both
            # succeed, overdrawing the balance.
            balance = (
                LeaveBalance.objects
                .select_for_update()
                .get(employee=request.user.employee, leave_type=data["leave_type"])
            )

            requested_days = data["number_of_days"]
            if balance.available_days < requested_days:
                raise UnprocessableEntityError(
                    error_codes.INSUFFICIENT_LEAVE_BALANCE,
                    details={
                        "available_days": balance.available_days,
                        "requested_days": requested_days,
                    },
                )

            overlapping = LeaveApplication.objects.select_for_update().filter(
                employee=request.user.employee,
                status__in=["PENDING", "APPROVED"],
                start_date__lte=data["end_date"],
                end_date__gte=data["start_date"],
            )
            if overlapping.exists():
                raise ConflictError(error_codes.LEAVE_OVERLAPS_EXISTING)

            leave = LeaveApplication.objects.create(
                employee=request.user.employee,
                status="PENDING",
                **data,
            )
            # Optimistically reserve the days; released back on rejection.
            balance.available_days -= requested_days
            balance.save(update_fields=["available_days"])

        return Response(
            {"success": True, "message": "Leave application submitted.",
             "data": LeaveApplicationSerializer(leave).data},
            status=status.HTTP_201_CREATED,
        )


class ApproveLeaveView(APIView):
    """
    POST /api/leave/<id>/approve/

    Concurrency scenario under test (Task 4): two HR/manager users click
    "Approve" on the same leave request within milliseconds of each other.
    Expected: exactly one approval succeeds; the second gets a clear
    LEAVE_ALREADY_APPROVED / LEAVE_ALREADY_REJECTED 409, not a duplicate
    approval and not a silent no-op.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, leave_id, *args, **kwargs):
        with transaction.atomic():
            try:
                # select_for_update() takes a row-level lock for the
                # duration of this transaction. The second concurrent
                # request blocks here until the first COMMITs, then reads
                # the now-updated status and correctly gets a conflict
                # instead of racing past the status check.
                leave = LeaveApplication.objects.select_for_update().get(pk=leave_id)
            except LeaveApplication.DoesNotExist:
                raise NotFoundError(error_codes.NOT_FOUND, details={"leave_id": leave_id})

            if leave.status == "APPROVED":
                raise ConflictError(error_codes.LEAVE_ALREADY_APPROVED, details={"leave_id": leave_id})
            if leave.status == "REJECTED":
                raise ConflictError(error_codes.LEAVE_ALREADY_REJECTED, details={"leave_id": leave_id})
            if leave.status == "CANCELLED":
                raise ConflictError(error_codes.LEAVE_ALREADY_CANCELLED, details={"leave_id": leave_id})

            leave.status = "APPROVED"
            leave.approved_by = request.user
            leave.save(update_fields=["status", "approved_by"])

        return Response(
            {"success": True, "message": "Leave approved.",
             "data": LeaveApplicationSerializer(leave).data},
            status=status.HTTP_200_OK,
        )
