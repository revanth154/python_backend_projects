"""
Example integration: Employee Onboarding hardened per
API_RELIABILITY_REPORT.md — Task 1 & Task 3.

Duplicate risk here is less about two simultaneous clicks and more about
integration retries (HRIS import jobs, bulk-upload scripts) resending the
same onboarding payload after a network timeout — must not create two
Employee records for the same person.
"""

from __future__ import annotations

from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core import error_codes
from core.exceptions import ConflictError
from core.idempotency import idempotent

# from employees.models import Employee
# from employees.serializers import EmployeeOnboardingSerializer


class OnboardEmployeeView(APIView):
    """
    POST /api/employees/onboard/
    Header: Idempotency-Key: <client-generated-uuid>

    Belt-and-suspenders: idempotency key handles the retry case, and a
    DB-level unique constraint on (email) or (national_id) is the backstop
    that catches duplicates arriving via a completely different code path
    (e.g. a bulk CSV import) without an Idempotency-Key at all.
    """
    permission_classes = [IsAuthenticated]  # + IsHRAdmin in real app

    @idempotent(scope="employee.onboard", required=True)
    def post(self, request, *args, **kwargs):
        serializer = EmployeeOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                employee = Employee.objects.create(**serializer.validated_data)
        except IntegrityError:
            # Caught here for a friendlier, more specific message than the
            # generic INTEGRITY_ERROR the global handler would otherwise
            # produce, since we know exactly what constraint this is.
            raise ConflictError(
                error_codes.DUPLICATE_EMPLOYEE,
                details={"email": serializer.validated_data.get("email")},
            )

        return Response(
            {"success": True, "message": "Employee onboarded successfully.",
             "data": EmployeeOnboardingSerializer(employee).data},
            status=status.HTTP_201_CREATED,
        )
