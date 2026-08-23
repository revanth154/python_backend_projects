from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import PerformanceReview
from .serializers import PerformanceReviewSerializer


class PerformanceReviewViewSet(StandardModelViewSet):
    """
    CRUD API for PerformanceReview.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['rating', 'employee']
    """
    queryset = PerformanceReview.objects.all().select_related()
    serializer_class = PerformanceReviewSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['rating', 'employee']
    search_fields = ['employee__employee_code', 'review_period']
    ordering_fields = ['reviewed_on']
    ordering = ['reviewed_on']
