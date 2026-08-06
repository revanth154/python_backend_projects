from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from django.http import Http404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from .filters import AttendanceFilter
from api.pagination import StandardResultsSetPagination
from api.permissions import IsAdminOrHR

from employees.models import Employee

from .models import Attendance
from .serializers import (
    AttendanceSerializer,
    CheckInSerializer,
    CheckOutSerializer,
)
from .services import AttendanceService


class AttendanceViewSet(viewsets.ModelViewSet):
    """
    Enterprise Attendance Management APIs
    """

    queryset = Attendance.objects.select_related(
        "employee",
        "employee__department",
    )

    serializer_class = AttendanceSerializer

    pagination_class = StandardResultsSetPagination

    filter_backends = (
        DjangoFilterBackend,
        SearchFilter,
        OrderingFilter,
    )

    filterset_fields = (
        "employee",
        "status",
        "date",
    )

    search_fields = (
        "employee__employee_id",
        "employee__first_name",
        "employee__last_name",
        "employee__department__name",
    )

    ordering_fields = (
        "date",
        "check_in",
        "check_out",
        "working_hours",
        "overtime_hours",
    )

    ordering = (
        "-date",
    )

    def get_permissions(self):

        admin_actions = [
            "list",
            "create",
            "update",
            "partial_update",
            "destroy",
            "statistics",
            "dashboard",
            "analytics",
            "monthly_report",
        ]

        if self.action in admin_actions:
            return [IsAdminOrHR()]

        return [IsAuthenticated()]

    # ===================================================
    # CRUD
    # ===================================================

    def perform_create(self, serializer):
        AttendanceService.create_attendance(serializer)

    def perform_update(self, serializer):
        AttendanceService.update_attendance(serializer)

    def perform_destroy(self, instance):
        AttendanceService.delete_attendance(instance)

    # ===================================================
    # CHECK IN
    # ===================================================

    @action(
        detail=False,
        methods=["post"],
        url_path="check-in",
    )
    def check_in(self, request):

        serializer = CheckInSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        employee = get_object_or_404(
            Employee,
            employee_id=request.user.employee_id,
        )

        try:

            attendance = AttendanceService.check_in(
                employee=employee,
                remarks=serializer.validated_data.get(
                    "remarks",
                    "",
                ),
            )

            return Response(
                AttendanceSerializer(attendance).data,
                status=status.HTTP_201_CREATED,
            )
        except Http404:
            raise
        except Exception as exc:

            raise ValidationError(str(exc))

    # ===================================================
    # CHECK OUT
    # ===================================================

    @action(
        detail=False,
        methods=["post"],
        url_path="check-out",
    )
    def check_out(self, request):

        serializer = CheckOutSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        employee = get_object_or_404(
            Employee,
            employee_id=request.user.employee_id,
        )

        try:

            attendance = AttendanceService.check_out(
                employee=employee,
                break_hours=serializer.validated_data.get(
                    "break_hours",
                    0,
                ),
                remarks=serializer.validated_data.get(
                    "remarks",
                    "",
                ),
            )

            return Response(
                AttendanceSerializer(attendance).data,
                status=status.HTTP_200_OK,
            )
        except Http404:
            raise
        except Exception as exc:
            print("CHECK OUT ERROR:",str(exc))
            raise ValidationError(str(exc))
        

    # ===================================================
    # MY ATTENDANCE
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="my-attendance",
    )
    def my_attendance(self, request):

        employee = get_object_or_404(
            Employee,
            employee_id=request.user.employee_id,
        )

        queryset = Attendance.objects.filter(
            employee=employee
        ).order_by("-date")

        page = self.paginate_queryset(queryset)

        if page is not None:

            serializer = AttendanceSerializer(
                page,
                many=True,
            )

            return self.get_paginated_response(
                serializer.data
            )

        serializer = AttendanceSerializer(
            queryset,
            many=True,
        )

        return Response(serializer.data)

    # ===================================================
    # MY SUMMARY
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="my-summary",
    )
    def my_summary(self, request):

        employee = get_object_or_404(
            Employee,
            employee_id=request.user.employee_id,
        )

        summary = AttendanceService.attendance_summary(
            employee
        )

        return Response(
            summary,
            status=status.HTTP_200_OK,
        )

    # ===================================================
    # DASHBOARD
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="dashboard",
    )
    def dashboard(self, request):

        dashboard = AttendanceService.dashboard_statistics()

        return Response(
            dashboard,
            status=status.HTTP_200_OK,
        )

    # ===================================================
    # MONTHLY REPORT
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="monthly-report",
    )
    def monthly_report(self, request):

        month = request.query_params.get("month")
        year = request.query_params.get("year")

        if not month:
            raise ValidationError(
                "Month query parameter is required."
            )

        try:
            month = int(month)
        except ValueError:
            raise ValidationError(
                "Month must be an integer."
            )

        if year:
            try:
                year = int(year)
            except ValueError:
                raise ValidationError(
                    "Year must be an integer."
                )

        queryset = AttendanceService.monthly_report(
            month=month,
            year=year,
        )

        page = self.paginate_queryset(queryset)

        if page is not None:

            serializer = AttendanceSerializer(
                page,
                many=True,
            )

            return self.get_paginated_response(
                serializer.data
            )

        serializer = AttendanceSerializer(
            queryset,
            many=True,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )
        # ===================================================
    # DEPARTMENT ANALYTICS
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="analytics",
    )
    def analytics(self, request):

        data = AttendanceService.department_statistics()

        return Response(
            data,
            status=status.HTTP_200_OK,
        )

    # ===================================================
    # EMPLOYEE PERFORMANCE
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="performance",
    )
    def performance(self, request):

        employee = get_object_or_404(
            Employee,
            employee_id=request.user.employee_id,
        )

        data = AttendanceService.employee_performance(
            employee
        )

        return Response(
            data,
            status=status.HTTP_200_OK,
        )

    # ===================================================
    # ATTENDANCE STATISTICS
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="statistics",
    )
    def statistics(self, request):

        data = AttendanceService.attendance_statistics()

        return Response(
            data,
            status=status.HTTP_200_OK,
        )

    # ===================================================
    # PDF REPORT
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="export/pdf",
    )
    def export_pdf(self, request):

        month = request.query_params.get("month")
        year = request.query_params.get("year")

        pdf = AttendanceService.export_pdf(
            month=month,
            year=year,
        )

        return pdf

    # ===================================================
    # EXCEL REPORT
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="export/excel",
    )
    def export_excel(self, request):

        month = request.query_params.get("month")
        year = request.query_params.get("year")

        excel = AttendanceService.export_excel(
            month=month,
            year=year,
        )

        return excel

    # ===================================================
    # CSV REPORT
    # ===================================================

    @action(
        detail=False,
        methods=["get"],
        url_path="export/csv",
    )
    def export_csv(self, request):

        month = request.query_params.get("month")
        year = request.query_params.get("year")

        csv_file = AttendanceService.export_csv(
            month=month,
            year=year,
        )

        return csv_file