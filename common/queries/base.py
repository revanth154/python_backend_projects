"""
Base repository/query class.

A "query" (repository) object owns ORM access for one model: filtering,
annotation, and read patterns that would otherwise be copy-pasted across
views and services. It never contains business rules — only data-shape and
data-access concerns (which fields to select_related, how to paginate,
common filter combinations).

Rule of thumb: if a piece of code decides *whether* an operation is allowed,
it belongs in a service or validator. If it decides *how to fetch/shape*
data, it belongs here.
"""
from django.core.exceptions import ObjectDoesNotExist
from common.exceptions import ResourceNotFound


class BaseQuery:
    model = None  # subclasses set this

    @classmethod
    def base_queryset(cls):
        """Override to add default select_related/prefetch_related/filters
        (e.g. excluding soft-deleted rows) applied to every query below."""
        return cls.model.objects.all()

    @classmethod
    def get_by_id(cls, pk):
        try:
            return cls.base_queryset().get(pk=pk)
        except ObjectDoesNotExist:
            raise ResourceNotFound(
                f"{cls.model.__name__} with id={pk} was not found."
            )

    @classmethod
    def exists(cls, **filters) -> bool:
        return cls.base_queryset().filter(**filters).exists()
