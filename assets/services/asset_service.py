from django.utils import timezone

from common.services.base import BaseService
from assets.models import Asset, AssetAssignment
from assets.validators.asset_validators import AssetValidator
from assets.queries.asset_queries import AssetAssignmentQuery


class AssetService(BaseService):

    def assign_asset(self, asset: Asset, employee) -> AssetAssignment:
        AssetValidator.validate_available_for_assignment(asset)
        with self.atomic_operation():
            return AssetAssignment.objects.create(asset=asset, employee=employee)

    def return_asset(self, assignment: AssetAssignment, return_condition: str) -> AssetAssignment:
        AssetValidator.validate_can_return(assignment)
        with self.atomic_operation():
            assignment.returned_at = timezone.now()
            assignment.return_condition = return_condition
            assignment.save(update_fields=["returned_at", "return_condition"])

            asset = assignment.asset
            asset.condition = return_condition
            asset.save(update_fields=["condition"])
        return assignment

    def offboard_employee_assets(self, employee):
        """Called by EmployeeService when offboarding — ensures no asset
        stays assigned to a terminated employee. Previously a manual
        checklist step that was frequently skipped."""
        active_assignments = AssetAssignmentQuery.active_for_employee(employee.id)
        for assignment in active_assignments:
            self.return_asset(assignment, return_condition=Asset.Condition.GOOD)
