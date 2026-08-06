from django.db import transaction
from django.db.models import Count

from .models import Department


class DepartmentService:
    """
    Business logic for Department Management.
    """

    @staticmethod
    @transaction.atomic
    def create_department(serializer):
        return serializer.save()

    @staticmethod
    @transaction.atomic
    def update_department(serializer):
        return serializer.save()

    @staticmethod
    @transaction.atomic
    def delete_department(instance):
        instance.delete()

    @staticmethod
    def get_all_departments():
        return Department.objects.annotate(
            employee_count=Count("employees")
        ).order_by("name")

    @staticmethod
    def get_department_statistics():
        return Department.objects.annotate(
            employee_count=Count("employees")
        )