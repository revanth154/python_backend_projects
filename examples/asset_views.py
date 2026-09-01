"""
Example integration: Asset Assignment hardened per
API_RELIABILITY_REPORT.md — Task 1, Task 3, Task 4.

Concurrency scenario under test: two employees simultaneously try to
reserve/be-assigned the same laptop. Expected: exactly one assignment
succeeds; the loser gets ASSET_ALREADY_ASSIGNED, not a silent overwrite.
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

# from assets.models import Asset, AssetAssignment
# from assets.serializers import AssetAssignmentSerializer


class AssignAssetView(APIView):
    """
    POST /api/assets/<asset_id>/assign/
    Body: {"employee_id": 101}
    Header: Idempotency-Key: <client-generated-uuid>
    """
    permission_classes = [IsAuthenticated]

    @idempotent(scope="asset.assign", required=True)
    def post(self, request, asset_id, *args, **kwargs):
        employee_id = request.data.get("employee_id")

        with transaction.atomic():
            try:
                # Lock the specific asset row. The second of two concurrent
                # "assign this laptop" requests blocks until the first
                # commits, then correctly observes is_assigned=True.
                asset = Asset.objects.select_for_update().get(pk=asset_id)
            except Asset.DoesNotExist:
                raise NotFoundError(error_codes.ASSET_NOT_FOUND, details={"asset_id": asset_id})

            if asset.status == "MAINTENANCE":
                raise ConflictError(error_codes.ASSET_UNDER_MAINTENANCE, details={"asset_id": asset_id})
            if asset.status == "ASSIGNED":
                raise ConflictError(
                    error_codes.ASSET_ALREADY_ASSIGNED,
                    details={"asset_id": asset_id, "currently_assigned_to": asset.assigned_to_id},
                )

            assignment = AssetAssignment.objects.create(
                asset=asset, employee_id=employee_id, assigned_by=request.user,
            )
            asset.status = "ASSIGNED"
            asset.assigned_to_id = employee_id
            asset.save(update_fields=["status", "assigned_to_id"])

        return Response(
            {"success": True, "message": "Asset assigned successfully.",
             "data": AssetAssignmentSerializer(assignment).data},
            status=status.HTTP_201_CREATED,
        )
