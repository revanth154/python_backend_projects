from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
...
from django.shortcuts import get_object_or_404
from rest_framework import status, generics, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Asset, SupportTicket, SoftwareLicense
from .serializers import (
    AssetSerializer,
    AssetAssignmentSerializer,
    AssignAssetInputSerializer,
    ReturnAssetInputSerializer,
    SupportTicketSerializer,
    SupportTicketCreateSerializer,
    SupportTicketUpdateSerializer,
    SoftwareLicenseSerializer,
)
from .permissions import IsAdminOrITTeam, IsAdminOrITTeamStrict, IsOwnerOrITStaff, CanManageLicenses, get_user_role, ROLE_ADMIN, ROLE_IT_TEAM
from .services import asset_service, license_service
from . import reports

User = get_user_model()


def _handle_validation_error(exc):
    detail = exc.message if hasattr(exc, "message") else exc.messages
    return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------------------------
# Asset CRUD  ->  /api/v1/assets/
# ---------------------------------------------------------------------------

class AssetViewSet(viewsets.ModelViewSet):
    """
    POST   /api/v1/assets/
    GET    /api/v1/assets/
    GET    /api/v1/assets/{id}/
    PUT    /api/v1/assets/{id}/
    DELETE /api/v1/assets/{id}/
    """
    queryset = Asset.objects.all()
    serializer_class = AssetSerializer
    permission_classes = [IsAdminOrITTeam]
    filterset_fields = ["status", "category"]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            asset = asset_service.create_asset(actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(self.get_serializer(asset).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


# ---------------------------------------------------------------------------
# Asset Assignment APIs
# ---------------------------------------------------------------------------

class AssetAssignView(APIView):
    """POST /api/v1/assets/assign/"""
    permission_classes = [IsAdminOrITTeam]

    def post(self, request):
        serializer = AssignAssetInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        asset = get_object_or_404(Asset, pk=data["asset_id"])
        employee = get_object_or_404(User, pk=data["employee_id"])

        try:
            assignment = asset_service.assign_asset(
                asset=asset,
                employee=employee,
                assigned_by=request.user,
                expected_return_date=data.get("expected_return_date"),
            )
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)

        return Response(
            AssetAssignmentSerializer(assignment).data, status=status.HTTP_201_CREATED
        )


class AssetReturnView(APIView):
    """PUT /api/v1/assets/return/"""
    permission_classes = [IsAdminOrITTeam]

    def put(self, request):
        serializer = ReturnAssetInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        asset = get_object_or_404(Asset, pk=data["asset_id"])
        try:
            assignment = asset_service.return_asset(
                asset=asset,
                returned_by=request.user,
                condition_notes=data.get("condition_notes", ""),
            )
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)

        return Response(AssetAssignmentSerializer(assignment).data)


class MyAssetsView(generics.ListAPIView):
    """GET /api/v1/assets/my-assets/"""
    serializer_class = AssetSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Asset.objects.filter(
            assignments__employee=self.request.user,
            assignments__returned_at__isnull=True,
        )


# ---------------------------------------------------------------------------
# IT Support Ticket APIs
# ---------------------------------------------------------------------------

class SupportTicketViewSet(viewsets.ModelViewSet):
    """
    POST /api/v1/support/tickets/
    GET  /api/v1/support/tickets/
    PUT  /api/v1/support/tickets/{id}/
    """
    queryset = SupportTicket.objects.all()
    permission_classes = [IsOwnerOrITStaff]
    http_method_names = ["get", "post", "put", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        role = get_user_role(self.request.user)
        if role in (ROLE_ADMIN, ROLE_IT_TEAM):
            return qs
        return qs.filter(employee=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return SupportTicketCreateSerializer
        if self.action in ("update", "partial_update"):
            return SupportTicketUpdateSerializer
        return SupportTicketSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            ticket = asset_service.create_ticket(employee=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(SupportTicketSerializer(ticket).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            ticket = asset_service.update_ticket(ticket=instance, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(SupportTicketSerializer(ticket).data)

    @action(detail=True, methods=["put"], url_path="close")
    def close(self, request, pk=None):
        """PUT /api/v1/support/tickets/{id}/close/"""
        ticket = self.get_object()
        resolution_notes = request.data.get("resolution_notes")
        try:
            ticket = asset_service.close_ticket(
                ticket=ticket, closed_by=request.user, resolution_notes=resolution_notes
            )
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(SupportTicketSerializer(ticket).data)

    @action(detail=True, methods=["put"], url_path="assign", permission_classes=[IsAdminOrITTeam])
    def assign(self, request, pk=None):
        """PUT /api/v1/support/tickets/{id}/assign/ (bonus convenience endpoint)"""
        ticket = self.get_object()
        engineer = get_object_or_404(User, pk=request.data.get("engineer_id"))
        try:
            ticket = asset_service.assign_ticket(ticket=ticket, engineer=engineer, assigned_by=request.user)
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(SupportTicketSerializer(ticket).data)


# ---------------------------------------------------------------------------
# Software License APIs
# ---------------------------------------------------------------------------

class SoftwareLicenseViewSet(viewsets.ModelViewSet):
    queryset = SoftwareLicense.objects.all()
    serializer_class = SoftwareLicenseSerializer
    permission_classes = [CanManageLicenses]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            lic = license_service.create_license(actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(self.get_serializer(lic).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["put"])
    def assign(self, request, pk=None):
        lic = self.get_object()
        employee = get_object_or_404(User, pk=request.data.get("employee_id"))
        try:
            lic = license_service.assign_license(license_obj=lic, employee=employee, actor=request.user)
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(self.get_serializer(lic).data)

    @action(detail=True, methods=["put"])
    def renew(self, request, pk=None):
        lic = self.get_object()
        try:
            lic = license_service.renew_license(
                license_obj=lic, new_expiry_date=request.data.get("expiry_date"), actor=request.user
            )
        except DjangoValidationError as exc:
            return _handle_validation_error(exc)
        return Response(self.get_serializer(lic).data)


# ---------------------------------------------------------------------------
# Dashboard & Reports  (Module 7 & 8)
# ---------------------------------------------------------------------------

class DashboardView(APIView):
    """GET /api/v1/dashboard/"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(reports.dashboard_summary())


class AssetReportView(APIView):
    permission_classes = [IsAdminOrITTeamStrict]

    def get(self, request):
        fmt = request.query_params.get("export", "json")
        return reports.export_asset_report(fmt)


class SupportReportView(APIView):
    permission_classes = [IsAdminOrITTeamStrict]

    def get(self, request):
        fmt = request.query_params.get("export", "json")
        return reports.export_support_report(fmt)


class LicenseReportView(APIView):
    permission_classes = [IsAdminOrITTeamStrict]

    def get(self, request):
        fmt = request.query_params.get("export", "json")
        return reports.export_license_report(fmt)
