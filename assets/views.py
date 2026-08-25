from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from employee.queries.employee_queries import EmployeeQuery
from .queries.asset_queries import AssetQuery, AssetAssignmentQuery
from .serializers import AssetSerializer, AssetAssignmentSerializer, ReturnAssetSerializer
from .services.asset_service import AssetService


class AssetViewSet(viewsets.ViewSet):

    def list(self, request):
        return Response(AssetSerializer(AssetQuery.available(), many=True).data)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        asset = AssetQuery.get_by_id(pk)
        employee = EmployeeQuery.get_by_id(request.data["employee_id"])
        assignment = AssetService(actor=request.user).assign_asset(asset, employee)
        return Response(AssetAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED)


class AssetAssignmentViewSet(viewsets.ViewSet):

    @action(detail=True, methods=["post"])
    def return_asset(self, request, pk=None):
        assignment = AssetAssignmentQuery.get_by_id(pk)
        serializer = ReturnAssetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = AssetService(actor=request.user).return_asset(assignment, **serializer.validated_data)
        return Response(AssetAssignmentSerializer(updated).data)
