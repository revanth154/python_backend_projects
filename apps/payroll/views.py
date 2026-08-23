from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Payslip
from .serializers import PayslipSerializer


class PayslipViewSet(StandardModelViewSet):
    """
    CRUD API for Payslip.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['month', 'year', 'employee']
    """
    queryset = Payslip.objects.all().select_related()
    serializer_class = PayslipSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['month', 'year', 'employee']
    search_fields = ['employee__employee_code']
    ordering_fields = ['year', 'month']
    ordering = ['year', 'month']
