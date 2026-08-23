from core.mixins import StandardModelViewSet
from core.permissions import IsHR, ReadOnlyOrHR
from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(StandardModelViewSet):
    """
    CRUD API for Notification.
    Auth: JWT required (see hrms/settings.py DEFAULT_AUTHENTICATION_CLASSES).
    Permissions: read for any authenticated user, write restricted to HR/Admin.
    Supports ?search=, ?ordering=, and filtering on: ['is_read', 'recipient']
    """
    queryset = Notification.objects.all().select_related()
    serializer_class = NotificationSerializer
    permission_classes = [ReadOnlyOrHR]
    filterset_fields = ['is_read', 'recipient']
    search_fields = ['title']
    ordering_fields = ['created_on']
    ordering = ['created_on']
