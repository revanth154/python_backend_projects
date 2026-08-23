from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Asset
from .serializers import AssetSerializer


class AssetViewSet(StandardModelViewSet):
    """
    CRUD API for Asset.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['status', 'category', 'assigned_to']
    """
    queryset = Asset.objects.all().select_related()
    serializer_class = AssetSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['status', 'category', 'assigned_to']
    search_fields = ['asset_code', 'name', 'category']
    ordering_fields = ['purchase_date']
    ordering = ['purchase_date']
