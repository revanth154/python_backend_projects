from datetime import date, timedelta

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status, filters as drf_filters
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Employee
from . import reports as reports_module
from .filters import LeaveRequestFilter
from .models import LeaveRequest, LeaveBalance
from .permissions import IsEmployee, IsManager, IsHR
from .serializers import (
    LeaveRequestSerializer, LeaveApplySerializer, LeaveDecisionSerializer,
    LeaveBalanceSerializer, EmployeeLeaveSummarySerializer,
)
from .services import LeaveService


def _employee(request):
    return getattr(request.user, 'employee_profile', None)


def _run(fn, *args, **kwargs):
    """Run a service call, translating Django ValidationError -> DRF 400."""
    try:
        return fn(*args, **kwargs)
    except DjangoValidationError as exc:
        raise DRFValidationError(exc.messages if hasattr(exc, 'messages') else str(exc))


# ===================================================================== #
# Module 3: Employee APIs
# ===================================================================== #
class ApplyLeaveView(APIView):
    """POST /api/v1/leaves/apply/"""

    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request):
        serializer = LeaveApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        employee = _employee(request)

        leave_request = _run(
            LeaveService.apply_leave,
            employee=employee,
            leave_type=serializer.validated_data['leave_type'],
            start_date=serializer.validated_data['start_date'],
            end_date=serializer.validated_data['end_date'],
            reason=serializer.validated_data.get('reason', ''),
            is_hr_override=employee.is_hr or employee.is_admin,
        )
        return Response(LeaveRequestSerializer(leave_request).data, status=status.HTTP_201_CREATED)


class MyLeavesView(generics.ListAPIView):
    """GET /api/v1/leaves/my-leaves/"""

    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated, IsEmployee]
    filter_backends = [DjangoFilterBackend, drf_filters.OrderingFilter]
    filterset_class = LeaveRequestFilter
    ordering_fields = ['applied_at', 'start_date', 'status']

    def get_queryset(self):
        employee = _employee(self.request)
        return LeaveRequest.objects.filter(employee=employee).select_related('leave_type', 'employee__user')


class MyBalanceView(APIView):
    """GET /api/v1/leaves/my-balance/"""

    permission_classes = [IsAuthenticated, IsEmployee]

    def get(self, request):
        employee = _employee(request)
        year = int(request.query_params.get('year', timezone.now().year))
        summary = LeaveService.employee_leave_summary(employee, year=year)
        return Response(EmployeeLeaveSummarySerializer(summary, many=True).data)


class CancelLeaveView(APIView):
    """PUT /api/v1/leaves/{id}/cancel/"""

    permission_classes = [IsAuthenticated, IsEmployee]

    def put(self, request, pk):
        employee = _employee(request)
        leave_request = get_object_or_404(LeaveRequest, pk=pk)
        if leave_request.employee_id != employee.id and not (employee.is_hr or employee.is_admin):
            return Response({'detail': 'You can only cancel your own leave requests.'},
                             status=status.HTTP_403_FORBIDDEN)

        leave_request = _run(LeaveService.cancel_leave, leave_request=leave_request, cancelled_by=employee)
        return Response(LeaveRequestSerializer(leave_request).data)


# ===================================================================== #
# Module 3: Manager APIs
# ===================================================================== #
class PendingLeavesView(generics.ListAPIView):
    """GET /api/v1/leaves/pending/ - requests awaiting this manager's decision."""

    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated, IsManager]
    filter_backends = [DjangoFilterBackend]
    filterset_class = LeaveRequestFilter

    def get_queryset(self):
        employee = _employee(self.request)
        qs = LeaveRequest.objects.filter(status=LeaveRequest.Status.PENDING)
        if employee.is_hr or employee.is_admin:
            return qs.select_related('leave_type', 'employee__user')
        return qs.filter(employee__manager=employee).select_related('leave_type', 'employee__user')


class ApproveLeaveView(APIView):
    """PUT /api/v1/leaves/{id}/approve/ - manager-level approval."""

    permission_classes = [IsAuthenticated, IsManager]

    def put(self, request, pk):
        approver = _employee(request)
        leave_request = get_object_or_404(LeaveRequest, pk=pk)
        if not (approver.is_hr or approver.is_admin) and leave_request.employee.manager_id != approver.id:
            return Response({'detail': "You can only approve your team's leave requests."},
                             status=status.HTTP_403_FORBIDDEN)

        serializer = LeaveDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        leave_request = _run(
            LeaveService.approve_leave,
            leave_request=leave_request, approver=approver, level='MANAGER',
            comments=serializer.validated_data.get('comments', ''),
        )
        return Response(LeaveRequestSerializer(leave_request).data)


class RejectLeaveView(APIView):
    """PUT /api/v1/leaves/{id}/reject/ - manager-level rejection."""

    permission_classes = [IsAuthenticated, IsManager]

    def put(self, request, pk):
        rejecter = _employee(request)
        leave_request = get_object_or_404(LeaveRequest, pk=pk)
        if not (rejecter.is_hr or rejecter.is_admin) and leave_request.employee.manager_id != rejecter.id:
            return Response({'detail': "You can only reject your team's leave requests."},
                             status=status.HTTP_403_FORBIDDEN)

        serializer = LeaveDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        leave_request = _run(
            LeaveService.reject_leave,
            leave_request=leave_request, rejected_by=rejecter, level='MANAGER',
            comments=serializer.validated_data.get('comments', ''),
        )
        return Response(LeaveRequestSerializer(leave_request).data)


# ===================================================================== #
# Module 3: HR/Admin APIs
# ===================================================================== #
class AllLeavesView(generics.ListAPIView):
    """GET /api/v1/leaves/ - full list with Module 6 filters."""

    queryset = LeaveRequest.objects.select_related('leave_type', 'employee__user', 'employee__department')
    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated, IsHR]
    filter_backends = [DjangoFilterBackend, drf_filters.OrderingFilter]
    filterset_class = LeaveRequestFilter
    ordering_fields = ['applied_at', 'start_date', 'status']


class LeaveReportView(APIView):
    """GET /api/v1/leaves/report/ - Module 8 analytics."""

    permission_classes = [IsAuthenticated, IsHR]

    def get(self, request):
        year = int(request.query_params.get('year', timezone.now().year))
        department_code = request.query_params.get('department')

        data = {'company_analytics': reports_module.company_analytics(year=year)}
        if department_code:
            from accounts.models import Department
            department = get_object_or_404(Department, code=department_code)
            data['department_report'] = reports_module.department_leave_report(department, year=year)
        return Response(data)


class FinalApproveLeaveView(APIView):
    """PUT /api/v1/leaves/{id}/final-approve/ - HR final approval."""

    permission_classes = [IsAuthenticated, IsHR]

    def put(self, request, pk):
        approver = _employee(request)
        leave_request = get_object_or_404(LeaveRequest, pk=pk)
        serializer = LeaveDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        leave_request = _run(
            LeaveService.approve_leave,
            leave_request=leave_request, approver=approver, level='HR',
            comments=serializer.validated_data.get('comments', ''),
        )
        return Response(LeaveRequestSerializer(leave_request).data)


# ===================================================================== #
# Module 7: Leave Calendar & Dashboard
# ===================================================================== #
class MonthlyLeaveCalendarView(APIView):
    """GET /api/v1/leaves/calendar/monthly/?year=&month="""

    permission_classes = [IsAuthenticated, IsEmployee]

    def get(self, request):
        today = timezone.localdate()
        year = int(request.query_params.get('year', today.year))
        month = int(request.query_params.get('month', today.month))

        qs = LeaveRequest.objects.filter(
            status='APPROVED', start_date__year=year, start_date__month=month
        ).select_related('employee__user', 'leave_type')

        data = [
            {
                'employee': lr.employee.employee_code,
                'leave_type': lr.leave_type.code,
                'start_date': lr.start_date,
                'end_date': lr.end_date,
            }
            for lr in qs
        ]
        return Response({'year': year, 'month': month, 'leaves': data})


class TeamLeaveCalendarView(APIView):
    """GET /api/v1/leaves/calendar/team/ - manager's team calendar."""

    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):
        manager = _employee(request)
        today = timezone.localdate()
        start = date(int(request.query_params.get('year', today.year)),
                     int(request.query_params.get('month', today.month)), 1)
        next_month = start.replace(day=28) + timedelta(days=4)
        end = next_month - timedelta(days=next_month.day)

        team = Employee.objects.filter(manager=manager) if not (manager.is_hr or manager.is_admin) \
            else Employee.objects.all()

        qs = LeaveRequest.objects.filter(
            employee__in=team, status='APPROVED', start_date__lte=end, end_date__gte=start,
        ).select_related('employee__user', 'leave_type')

        data = [
            {
                'employee': lr.employee.employee_code,
                'leave_type': lr.leave_type.code,
                'start_date': lr.start_date,
                'end_date': lr.end_date,
            }
            for lr in qs
        ]
        return Response({'start': start, 'end': end, 'leaves': data})


class UpcomingLeavesView(generics.ListAPIView):
    """GET /api/v1/leaves/calendar/upcoming/"""

    serializer_class = LeaveRequestSerializer
    permission_classes = [IsAuthenticated, IsEmployee]

    def get_queryset(self):
        employee = _employee(self.request)
        today = timezone.localdate()
        qs = LeaveRequest.objects.filter(status='APPROVED', start_date__gte=today)
        if employee.is_hr or employee.is_admin:
            return qs.select_related('leave_type', 'employee__user')
        if employee.is_manager:
            return qs.filter(employee__manager=employee).select_related('leave_type', 'employee__user')
        return qs.filter(employee=employee).select_related('leave_type', 'employee__user')


class EmployeesOnLeaveTodayView(APIView):
    """GET /api/v1/leaves/calendar/on-leave-today/"""

    permission_classes = [IsAuthenticated, IsEmployee]

    def get(self, request):
        today = timezone.localdate()
        qs = LeaveRequest.objects.filter(
            status='APPROVED', start_date__lte=today, end_date__gte=today
        ).select_related('employee__user', 'leave_type')
        data = [
            {'employee': lr.employee.employee_code, 'leave_type': lr.leave_type.code,
             'end_date': lr.end_date}
            for lr in qs
        ]
        return Response(data)


class DashboardView(APIView):
    """
    GET /api/v1/leaves/dashboard/
    Employees on Leave Today, Upcoming Leave Requests, Pending Approvals.
    """

    permission_classes = [IsAuthenticated, IsEmployee]

    def get(self, request):
        employee = _employee(request)
        today = timezone.localdate()

        on_leave_today = LeaveRequest.objects.filter(
            status='APPROVED', start_date__lte=today, end_date__gte=today
        ).count()

        upcoming = LeaveRequest.objects.filter(status='APPROVED', start_date__gt=today).count()

        if employee.is_hr or employee.is_admin:
            pending = LeaveRequest.objects.filter(status__in=['PENDING', 'MANAGER_APPROVED']).count()
        elif employee.is_manager:
            pending = LeaveRequest.objects.filter(status='PENDING', employee__manager=employee).count()
        else:
            pending = LeaveRequest.objects.filter(status='PENDING', employee=employee).count()

        return Response({
            'employees_on_leave_today': on_leave_today,
            'upcoming_leave_requests': upcoming,
            'pending_approvals': pending,
        })


# ===================================================================== #
# Module 9: Export endpoints
# ===================================================================== #
class ExportLeaveTransactionsCSVView(APIView):
    """GET /api/v1/leaves/export/transactions.csv"""

    permission_classes = [IsAuthenticated, IsHR]

    def get(self, request):
        qs = LeaveRequestFilter(request.query_params, queryset=LeaveRequest.objects.all()).qs
        return reports_module.export_leave_transactions_csv(qs)


class ExportEmployeeLeaveHistoryPDFView(APIView):
    permission_classes = [IsAuthenticated, IsEmployee]

    def get(self, request, employee_code):
        employee = get_object_or_404(Employee, employee_code=employee_code)
        requester = _employee(request)
        if not (requester.is_hr or requester.is_admin) and requester.id != employee.id:
            return Response({'detail': 'Not permitted.'}, status=status.HTTP_403_FORBIDDEN)
        year = request.query_params.get('year')
        return reports_module.export_employee_leave_history_pdf(employee, year=int(year) if year else None)


class ExportLeaveApprovalReportPDFView(APIView):
    permission_classes = [IsAuthenticated, IsHR]

    def get(self, request):
        qs = LeaveRequestFilter(request.query_params, queryset=LeaveRequest.objects.all()).qs
        return reports_module.export_leave_approval_report_pdf(qs)


class ExportAnnualLeaveRegisterExcelView(APIView):
    permission_classes = [IsAuthenticated, IsHR]

    def get(self, request):
        year = request.query_params.get('year')
        return reports_module.export_annual_leave_register_excel(year=int(year) if year else None)


class ExportDepartmentLeaveSummaryExcelView(APIView):
    permission_classes = [IsAuthenticated, IsHR]

    def get(self, request):
        year = request.query_params.get('year')
        return reports_module.export_department_leave_summary_excel(year=int(year) if year else None)
