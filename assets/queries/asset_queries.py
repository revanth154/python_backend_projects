from common.queries.base import BaseQuery
from assets.models import Asset, AssetAssignment


class AssetQuery(BaseQuery):
    model = Asset

    @classmethod
    def available(cls):
        assigned_ids = AssetAssignment.objects.filter(returned_at__isnull=True).values_list("asset_id", flat=True)
        return Asset.objects.exclude(id__in=assigned_ids).exclude(condition=Asset.Condition.RETIRED)


class AssetAssignmentQuery(BaseQuery):
    model = AssetAssignment

    @classmethod
    def active_for_employee(cls, employee_id):
        return AssetAssignment.objects.filter(employee_id=employee_id, returned_at__isnull=True).select_related("asset")

    @classmethod
    def active_for_asset(cls, asset_id):
        return AssetAssignment.objects.filter(asset_id=asset_id, returned_at__isnull=True).first()
