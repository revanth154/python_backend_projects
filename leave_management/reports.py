from django.db.models import (
    Avg,
    Count,
    Sum,
    F,
    ExpressionWrapper,
    DecimalField,
)
from django.db.models.functions import ExtractMonth

from .models import (
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
)


class LeaveReportService:
    """
    Enterprise Leave Reports & Analytics
    """

    @staticmethod
    def employee_leave_summary(employee):
        """
        Employee Leave Summary
        """

        return list(
            LeaveBalance.objects.filter(
                employee=employee
            ).values(
                "leave_type__name",
                "allocated_days",
                "used_days",
                "remaining_days",
            )
        )

    @staticmethod
    def department_leave_report():
        """
        Department Leave Report
        """

        return list(
            LeaveRequest.objects.values(
                "employee__department__name"
            ).annotate(
                total_requests=Count("id"),
                total_days=Sum("total_days"),
            ).order_by(
                "employee__department__name"
            )
        )

    @staticmethod
    def company_leave_statistics():
        """
        Leave count grouped by status.
        """

        return list(
            LeaveRequest.objects.values(
                "status"
            ).annotate(
                total=Count("id")
            ).order_by(
                "status"
            )
        )

    @staticmethod
    def most_used_leave_type():
        """
        Most used leave type.
        """

        return list(
            LeaveRequest.objects.values(
                "leave_type__name"
            ).annotate(
                total_requests=Count("id"),
                total_days=Sum("total_days"),
            ).order_by("-total_days")
        )

    @staticmethod
    def monthly_leave_trend():
        """
        Monthly Leave Trend
        """

        return list(
            LeaveRequest.objects.annotate(
                month=ExtractMonth("start_date")
            ).values(
                "month"
            ).annotate(
                total_requests=Count("id"),
                total_days=Sum("total_days"),
            ).order_by("month")
        )

    @staticmethod
    def average_leave_per_employee():
        """
        Average leave used per employee.
        """

        return LeaveBalance.objects.aggregate(
            average_used_leave=Avg("used_days")
        )

    @staticmethod
    def employees_with_zero_balance():
        """
        Employees whose leave balance is zero.
        """

        return list(
            LeaveBalance.objects.filter(
                remaining_days=0
            ).values(
                "employee__employee_id",
                "employee__first_name",
                "employee__last_name",
                "leave_type__name",
            )
        )

    @staticmethod
    def pending_leave_requests():
        """
        Pending Leave Requests
        """

        return list(
            LeaveRequest.objects.filter(
                status__in=[
                    LeaveStatus.PENDING_MANAGER,
                    LeaveStatus.PENDING_HR,
                ]
            ).values(
                "employee__employee_id",
                "employee__first_name",
                "leave_type__name",
                "start_date",
                "end_date",
                "status",
            )
        )

    @staticmethod
    def approved_leave_summary():
        """
        Approved Leave Summary
        """

        return list(
            LeaveRequest.objects.filter(
                status=LeaveStatus.APPROVED
            ).values(
                "employee__department__name"
            ).annotate(
                approved_requests=Count("id"),
                approved_days=Sum("total_days"),
            )
        )

    @staticmethod
    def rejected_leave_summary():
        """
        Rejected Leave Summary
        """

        return list(
            LeaveRequest.objects.filter(
                status=LeaveStatus.REJECTED
            ).values(
                "employee__department__name"
            ).annotate(
                rejected_requests=Count("id")
            )
        )

    @staticmethod
    def leave_utilization():
        """
        Leave Utilization Percentage
        """

        queryset = LeaveBalance.objects.annotate(
            utilization=ExpressionWrapper(
                (F("used_days") * 100.0) / F("allocated_days"),
                output_field=DecimalField(
                    max_digits=5,
                    decimal_places=2,
                ),
            )
        )

        return list(
            queryset.values(
                "employee__employee_id",
                "employee__first_name",
                "leave_type__name",
                "allocated_days",
                "used_days",
                "remaining_days",
                "utilization",
            )
        )

    @staticmethod
    def yearly_leave_report(year):
        """
        Yearly Leave Report
        """

        return list(
            LeaveRequest.objects.filter(
                start_date__year=year
            ).values(
                "employee__department__name"
            ).annotate(
                total_requests=Count("id"),
                total_leave_days=Sum("total_days"),
            ).order_by(
                "employee__department__name"
            )
        )

    @staticmethod
    def leave_balance_report():
        """
        Complete Leave Balance Report
        """

        return list(
            LeaveBalance.objects.values(
                "employee__employee_id",
                "employee__first_name",
                "employee__last_name",
                "leave_type__name",
                "allocated_days",
                "used_days",
                "remaining_days",
            ).order_by(
                "employee__employee_id"
            )
        )