from rest_framework import status
from rest_framework.views import APIView
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    UpdateAPIView,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import (
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
)
from .permissions import (
    IsEmployee,
    IsManager,
    IsHR,
)
from .serializers import (
    LeaveBalanceSerializer,
    LeaveRequestSerializer,
)
from .services import LeaveService
from .reports import LeaveReportService
from .exports import LeaveExportService
from .utils import get_logged_in_employee


class ApplyLeaveView(CreateAPIView):
    """
    Employee Apply Leave
    """

    serializer_class = LeaveRequestSerializer
    permission_classes = [
        IsAuthenticated,
        IsEmployee,
    ]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(
            raise_exception=True
        )

        employee = get_logged_in_employee(
            request.user
        )

        leave = LeaveService.apply_leave(
            employee=employee,
            validated_data=serializer.validated_data,
        )

        return Response(
            {
                "success": True,
                "message": "Leave applied successfully.",
                "data": LeaveRequestSerializer(
                    leave
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


class MyLeaveListView(ListAPIView):
    """
    Employee Leave History
    """

    serializer_class = LeaveRequestSerializer
    permission_classes = [
        IsAuthenticated,
    ]

    def get_queryset(self):

        employee = get_logged_in_employee(
            self.request.user
        )

        return (
            LeaveRequest.objects
            .filter(employee=employee)
            .select_related(
                "employee",
                "leave_type",
            )
            .order_by("-created_at")
        )


class MyLeaveBalanceView(ListAPIView):
    """
    Employee Leave Balance
    """

    serializer_class = LeaveBalanceSerializer
    permission_classes = [
        IsAuthenticated,
    ]

    def get_queryset(self):

        employee = get_logged_in_employee(
            self.request.user
        )

        return (
            LeaveBalance.objects
            .filter(employee=employee)
            .select_related(
                "employee",
                "leave_type",
            )
            .order_by("leave_type__name")
        )


class PendingLeaveView(ListAPIView):
    """
    Pending Manager Approvals
    """

    serializer_class = LeaveRequestSerializer
    permission_classes = [
        IsAuthenticated,
        IsManager,
    ]

    def get_queryset(self):

        return (
            LeaveRequest.objects
            .filter(
                status=LeaveStatus.PENDING_MANAGER
            )
            .select_related(
                "employee",
                "leave_type",
            )
            .order_by("created_at")
        )


class LeaveListView(ListAPIView):
    """
    HR/Admin View All Leave Requests
    """

    serializer_class = LeaveRequestSerializer
    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get_queryset(self):

        queryset = (
            LeaveRequest.objects
            .select_related(
                "employee",
                "leave_type",
            )
            .all()
            .order_by("-created_at")
        )

        status_param = self.request.query_params.get(
            "status"
        )

        leave_type = self.request.query_params.get(
            "leave_type"
        )

        employee = self.request.query_params.get(
            "employee"
        )

        if status_param:
            queryset = queryset.filter(
                status=status_param
            )

        if leave_type:
            queryset = queryset.filter(
                leave_type__code=leave_type
            )

        if employee:
            queryset = queryset.filter(
                employee__employee_id=employee
            )

        return queryset


class ApproveLeaveView(UpdateAPIView):
    """
    Manager Approval
    """

    queryset = (
        LeaveRequest.objects
        .select_related(
            "employee",
            "leave_type",
        )
    )

    serializer_class = LeaveRequestSerializer

    permission_classes = [
        IsAuthenticated,
        IsManager,
    ]

    def update(self, request, *args, **kwargs):

        leave = self.get_object()

        LeaveService.approve_leave(
            leave,
            request.data.get(
                "comments",
                "",
            ),
        )

        return Response(
            {
                "success": True,
                "message":
                "Leave approved successfully.",
            },
            status=status.HTTP_200_OK,
        )
class RejectLeaveView(UpdateAPIView):
    """
    Manager Reject Leave Request
    """

    queryset = (
        LeaveRequest.objects
        .select_related(
            "employee",
            "leave_type",
        )
    )

    serializer_class = LeaveRequestSerializer

    permission_classes = [
        IsAuthenticated,
        IsManager,
    ]

    def update(self, request, *args, **kwargs):

        leave = self.get_object()

        LeaveService.reject_leave(
            leave,
            request.data.get(
                "comments",
                "",
            ),
        )

        return Response(
            {
                "success": True,
                "message": "Leave rejected successfully.",
            },
            status=status.HTTP_200_OK,
        )


class FinalApproveLeaveView(UpdateAPIView):
    """
    HR Final Approval
    """

    queryset = (
        LeaveRequest.objects
        .select_related(
            "employee",
            "leave_type",
        )
    )

    serializer_class = LeaveRequestSerializer

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def update(self, request, *args, **kwargs):

        leave = self.get_object()

        LeaveService.final_approve(
            leave,
            request.data.get(
                "comments",
                "",
            ),
        )

        return Response(
            {
                "success": True,
                "message": "Leave approved by HR successfully.",
            },
            status=status.HTTP_200_OK,
        )


class CancelLeaveView(UpdateAPIView):
    """
    Employee Cancel Leave
    """

    queryset = (
        LeaveRequest.objects
        .select_related(
            "employee",
            "leave_type",
        )
    )

    serializer_class = LeaveRequestSerializer

    permission_classes = [
        IsAuthenticated,
        IsEmployee,
    ]

    def update(self, request, *args, **kwargs):

        leave = self.get_object()

        LeaveService.cancel_leave(
            leave
        )

        return Response(
            {
                "success": True,
                "message": "Leave cancelled successfully.",
            },
            status=status.HTTP_200_OK,
        )


class EmployeeLeaveSummaryView(APIView):
    """
    Logged-in Employee Leave Summary
    """

    permission_classes = [
        IsAuthenticated,
    ]

    def get(self, request):

        employee = get_logged_in_employee(
            request.user
        )

        data = LeaveReportService.employee_leave_summary(
            employee
        )

        return Response(
            {
                "success": True,
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


class DepartmentLeaveReportView(APIView):
    """
    Department Leave Report
    """

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get(self, request):

        data = LeaveReportService.department_leave_report()

        return Response(
            {
                "success": True,
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


class LeaveAnalyticsView(APIView):
    """
    Company Leave Analytics Dashboard
    """

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get(self, request):

        return Response(
            {
                "success": True,
                "statistics": LeaveReportService.company_leave_statistics(),
                "most_used_leave_type": LeaveReportService.most_used_leave_type(),
                "monthly_trend": LeaveReportService.monthly_leave_trend(),
                "average_leave": LeaveReportService.average_leave_per_employee(),
            },
            status=status.HTTP_200_OK,
        )
class LeavePDFExportView(APIView):
    """
    Export Leave Report as PDF
    """

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get(self, request):

        queryset = (
            LeaveRequest.objects
            .select_related(
                "employee",
                "leave_type",
            )
        )

        return LeaveExportService.export_leave_pdf(
            queryset
        )


class LeaveExcelExportView(APIView):
    """
    Export Leave Report as Excel
    """

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get(self, request):

        queryset = (
            LeaveRequest.objects
            .select_related(
                "employee",
                "leave_type",
            )
        )

        return LeaveExportService.export_leave_excel(
            queryset
        )


class LeaveCSVExportView(APIView):
    """
    Export Leave Report as CSV
    """

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get(self, request):

        queryset = (
            LeaveRequest.objects
            .select_related(
                "employee",
                "leave_type",
            )
        )

        return LeaveExportService.export_leave_csv(
            queryset
        )


class MonthlyLeaveCalendarView(APIView):
    """
    Monthly Leave Calendar
    """

    permission_classes = [
        IsAuthenticated,
    ]

    def get(self, request):

        year = request.query_params.get("year")
        month = request.query_params.get("month")

        data = LeaveService.monthly_calendar(
            year,
            month,
        )

        serializer = LeaveRequestSerializer(
            data,
            many=True,
        )

        return Response(serializer.data)


class TeamLeaveCalendarView(APIView):
    """
    Team Leave Calendar
    """

    permission_classes = [
        IsAuthenticated,
    ]

    def get(self, request):

        department = request.query_params.get(
            "department"
        )

        data = LeaveService.team_calendar(
            department
        )

        serializer = LeaveRequestSerializer(
            data,
            many=True,
        )

        return Response(serializer.data)


class EmployeesOnLeaveTodayView(APIView):
    """
    Employees Currently On Leave
    """

    permission_classes = [
        IsAuthenticated,
    ]

    def get(self, request):

        queryset = LeaveService.employees_on_leave_today()

        serializer = LeaveRequestSerializer(
            queryset,
            many=True,
        )

        return Response(serializer.data)


class UpcomingLeavesView(APIView):
    """
    Upcoming Leave Requests
    """

    permission_classes = [
        IsAuthenticated,
    ]

    def get(self, request):

        days = request.query_params.get(
            "days",
            7,
        )

        queryset = LeaveService.upcoming_leaves(
            int(days)
        )

        serializer = LeaveRequestSerializer(
            queryset,
            many=True,
        )

        return Response(serializer.data)