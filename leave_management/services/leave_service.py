from datetime import datetime
from decimal import Decimal
from datetime import date, timedelta
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from leave_management.models import (
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
)


class LeaveService:
    """
    Enterprise Leave Management Service.
    Contains all business logic for Leave Management.
    """

    @staticmethod
    def calculate_leave_days(start_date, end_date):
        """
        Calculate total leave days.
        """

        if end_date < start_date:
            raise ValidationError(
                "End date cannot be before start date."
            )

        return Decimal((end_date - start_date).days + 1)

    @staticmethod
    @transaction.atomic
    def initialize_leave_balance(employee):
        """
        Create yearly leave balance for every leave type.
        """

        current_year = timezone.now().year

        leave_types = LeaveType.objects.all()

        for leave_type in leave_types:

            LeaveBalance.objects.get_or_create(
                employee=employee,
                leave_type=leave_type,
                year=current_year,
                defaults={
                    "allocated_days": leave_type.annual_quota,
                    "used_days": Decimal("0.0"),
                    "remaining_days": Decimal(
                        leave_type.annual_quota
                    ),
                },
            )

        return True

    @staticmethod
    @transaction.atomic
    def apply_leave(employee, validated_data):
        """
        Employee applies for leave.
        """

        leave_type = validated_data["leave_type"]
        start_date = validated_data["start_date"]
        end_date = validated_data["end_date"]
        reason = validated_data["reason"]

        total_days = LeaveService.calculate_leave_days(
            start_date,
            end_date,
        )

        overlap = LeaveRequest.objects.filter(
            employee=employee,
            start_date__lte=end_date,
            end_date__gte=start_date,
        ).exclude(
            status__in=[
                LeaveStatus.REJECTED,
                LeaveStatus.CANCELLED,
            ]
        )

        if overlap.exists():
            raise ValidationError(
                "Overlapping leave request already exists."
            )

        balance = LeaveBalance.objects.filter(
            employee=employee,
            leave_type=leave_type,
            year=start_date.year,
        ).first()

        if balance is None:
            raise ValidationError(
                "Leave balance not initialized."
            )

        if balance.remaining_days < total_days:
            raise ValidationError(
                "Insufficient leave balance."
            )

        leave = LeaveRequest.objects.create(
            employee=employee,
            leave_type=leave_type,
            start_date=start_date,
            end_date=end_date,
            total_days=total_days,
            reason=reason,
        )

        return leave

    @staticmethod
    @transaction.atomic
    def approve_leave(leave, comments=""):
        """
        Manager Approval.
        """

        if leave.status != LeaveStatus.PENDING_MANAGER:
            raise ValidationError(
                "Leave is not pending manager approval."
            )

        leave.status = LeaveStatus.PENDING_HR
        leave.manager_comments = comments
        leave.save()

        return leave

    @staticmethod
    @transaction.atomic
    def final_approve(leave, comments=""):
        """
        HR Final Approval.
        """

        if leave.status != LeaveStatus.PENDING_HR:
            raise ValidationError(
                "Leave is not pending HR approval."
            )

        LeaveService.update_leave_balance(
            leave.employee,
            leave.leave_type,
            leave.total_days,
            leave.start_date.year,
        )

        leave.status = LeaveStatus.APPROVED
        leave.hr_comments = comments
        leave.approved_at = timezone.now()
        leave.save()

        return leave

    @staticmethod
    @transaction.atomic
    def reject_leave(leave, comments=""):
        """
        Reject Leave.
        """

        if leave.status in (
            LeaveStatus.APPROVED,
            LeaveStatus.CANCELLED,
        ):
            raise ValidationError(
                "Leave cannot be rejected."
            )

        leave.status = LeaveStatus.REJECTED
        leave.hr_comments = comments
        leave.save()

        return leave

    @staticmethod
    @transaction.atomic
    def cancel_leave(leave):
        """
        Cancel Leave.
        """

        if leave.status == LeaveStatus.CANCELLED:
            raise ValidationError(
                "Leave already cancelled."
            )

        if leave.status == LeaveStatus.APPROVED:

            balance = LeaveBalance.objects.get(
                employee=leave.employee,
                leave_type=leave.leave_type,
                year=leave.start_date.year,
            )

            balance.used_days -= leave.total_days
            balance.remaining_days += leave.total_days
            balance.save()

        leave.status = LeaveStatus.CANCELLED
        leave.save()

        return leave

    @staticmethod
    @transaction.atomic
    def update_leave_balance(
        employee,
        leave_type,
        total_days,
        year,
    ):
        """
        Update leave balance after HR approval.
        """

        balance = LeaveBalance.objects.get(
            employee=employee,
            leave_type=leave_type,
            year=year,
        )

        balance.used_days += total_days
        balance.remaining_days -= total_days
        balance.save()

        return balance

    @staticmethod
    def employee_leave_summary(employee):
        """
        Employee Leave Summary.
        """

        return LeaveBalance.objects.filter(
            employee=employee
        ).values(
            "leave_type__name",
            "allocated_days",
            "used_days",
            "remaining_days",
        )

    @staticmethod
    def leave_statistics():
        """
        Leave Statistics by Status.
        """

        return LeaveRequest.objects.values(
            "status"
        ).annotate(
            total=Count("id")
        )

    @staticmethod
    def leave_type_statistics():
        """
        Most used leave types.
        """

        return LeaveRequest.objects.values(
            "leave_type__name"
        ).annotate(
            total=Count("id"),
            days=Sum("total_days"),
        ).order_by("-days")

    @staticmethod
    def pending_manager_requests():
        """
        Pending Manager Approvals.
        """

        return LeaveRequest.objects.filter(
            status=LeaveStatus.PENDING_MANAGER
        )

    @staticmethod
    def pending_hr_requests():
        """
        Pending HR Approvals.
        """

        return LeaveRequest.objects.filter(
            status=LeaveStatus.PENDING_HR
        )

    @staticmethod
    def approved_requests():
        """
        Approved Leave Requests.
        """

        return LeaveRequest.objects.filter(
            status=LeaveStatus.APPROVED
        )

    @staticmethod
    def rejected_requests():
        """
        Rejected Leave Requests.
        """

        return LeaveRequest.objects.filter(
            status=LeaveStatus.REJECTED
        )
    @staticmethod
    def monthly_calendar(year, month):
        """
        Monthly Leave Calendar.
        """

        return LeaveRequest.objects.filter(
            start_date__year=year,
            start_date__month=month,
        ).select_related(
            "employee",
            "leave_type",
        )

    @staticmethod
    def team_calendar(department_id):
        """
        Team Leave Calendar.
        """

        return LeaveRequest.objects.filter(
            employee__department_id=department_id,
            status=LeaveStatus.APPROVED,
        ).select_related(
            "employee",
            "leave_type",
        )

    @staticmethod
    def employees_on_leave_today():
        """
        Employees currently on leave.
        """

        today = date.today()

        return LeaveRequest.objects.filter(
            start_date__lte=today,
            end_date__gte=today,
            status=LeaveStatus.APPROVED,
        ).select_related(
            "employee",
            "leave_type",
        )

    @staticmethod
    def upcoming_leaves(days=7):
        """
        Upcoming leave requests.
        """

        today = date.today()

        return LeaveRequest.objects.filter(
            start_date__gte=today,
            start_date__lte=today + timedelta(days=days),
        ).select_related(
            "employee",
            "leave_type",
        )
    @staticmethod
    def employee_yearly_summary(employee, year):
        """
        Employee yearly leave summary.
        """

        return LeaveBalance.objects.filter(
            employee=employee,
            year=year,
        )

    @staticmethod
    def department_leave_summary(department):
        """
        Department leave summary.
        """

        return LeaveRequest.objects.filter(
            employee__department=department,
        ).values(
            "leave_type__name",
        ).annotate(
            total_requests=Count("id"),
            total_days=Sum("total_days"),
        )

    @staticmethod
    def company_leave_summary():
        """
        Company leave summary.
        """

        return LeaveRequest.objects.values(
            "leave_type__name",
        ).annotate(
            requests=Count("id"),
            days=Sum("total_days"),
        ).order_by("-days")

    @staticmethod
    def leave_requests_by_status(status):
        """
        Filter leave requests by status.
        """

        return LeaveRequest.objects.filter(
            status=status,
        )

    @staticmethod
    def leave_requests_by_employee(employee):
        """
        Employee leave requests.
        """

        return LeaveRequest.objects.filter(
            employee=employee,
        )

    @staticmethod
    def leave_requests_by_department(department):
        """
        Department leave requests.
        """

        return LeaveRequest.objects.filter(
            employee__department=department,
        )

    @staticmethod
    def leave_requests_by_type(leave_type):
        """
        Leave type filter.
        """

        return LeaveRequest.objects.filter(
            leave_type=leave_type,
        )

    @staticmethod
    def leave_requests_by_year(year):
        """
        Filter by year.
        """

        return LeaveRequest.objects.filter(
            start_date__year=year,
        )

    @staticmethod
    def leave_requests_between(start_date, end_date):
        """
        Filter between dates.
        """

        return LeaveRequest.objects.filter(
            start_date__gte=start_date,
            end_date__lte=end_date,
        )

    @staticmethod
    def dashboard_statistics():
        """
        Dashboard statistics.
        """

        today = timezone.now().date()

        return {
            "employees_on_leave_today":
                LeaveRequest.objects.filter(
                    status=LeaveStatus.APPROVED,
                    start_date__lte=today,
                    end_date__gte=today,
                ).count(),

            "pending_manager":
                LeaveRequest.objects.filter(
                    status=LeaveStatus.PENDING_MANAGER,
                ).count(),

            "pending_hr":
                LeaveRequest.objects.filter(
                    status=LeaveStatus.PENDING_HR,
                ).count(),

            "approved":
                LeaveRequest.objects.filter(
                    status=LeaveStatus.APPROVED,
                ).count(),

            "rejected":
                LeaveRequest.objects.filter(
                    status=LeaveStatus.REJECTED,
                ).count(),

            "cancelled":
                LeaveRequest.objects.filter(
                    status=LeaveStatus.CANCELLED,
                ).count(),
        }

    @staticmethod
    def leave_utilization():
        """
        Company leave utilization.
        """

        return LeaveBalance.objects.aggregate(
            allocated=Sum("allocated_days"),
            used=Sum("used_days"),
            remaining=Sum("remaining_days"),
        )

    @staticmethod
    def employees_with_zero_balance():
        """
        Employees having zero balance.
        """

        return LeaveBalance.objects.filter(
            remaining_days=0,
        )

    @staticmethod
    def monthly_leave_trend(year):
        """
        Monthly leave trend.
        """

        return LeaveRequest.objects.filter(
            start_date__year=year,
        ).values(
            "start_date__month",
        ).annotate(
            total=Count("id"),
            days=Sum("total_days"),
        ).order_by("start_date__month")