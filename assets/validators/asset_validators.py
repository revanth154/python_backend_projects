from common.validators.base import BaseValidator
from assets.models import Asset, AssetAssignment


class AssetValidator(BaseValidator):

    @classmethod
    def validate_available_for_assignment(cls, asset: Asset):
        cls.require(asset.condition != Asset.Condition.RETIRED, "Cannot assign a retired asset.")
        currently_assigned = AssetAssignment.objects.filter(asset=asset, returned_at__isnull=True).exists()
        cls.require(not currently_assigned, "Asset is already assigned to another employee.")

    @classmethod
    def validate_can_return(cls, assignment: AssetAssignment):
        cls.require(assignment.returned_at is None, "This assignment has already been returned.")
