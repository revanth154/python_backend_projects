from rest_framework.viewsets import ModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from .pagination import StandardResultsPagination


class StandardModelViewSet(ModelViewSet):
    """
    Base ViewSet all HRMS module ViewSets inherit from.
    Wires up pagination, filtering, search, and ordering consistently
    so every module API behaves the same way.
    """
    pagination_class = StandardResultsPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
