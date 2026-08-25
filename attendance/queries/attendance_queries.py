from common.queries.base import BaseQuery
from attendance.models import AttendanceRecord


class AttendanceQuery(BaseQuery):
    model = AttendanceRecord

    @classmethod
    def base_queryset(cls):
        return AttendanceRecord.objects.select_related("employee")

    @classmethod
    def for_employee_on(cls, employee_id, date_):
        return cls.base_queryset().filter(employee_id=employee_id, date=date_).first()

    @classmethod
    def for_employee_in_range(cls, employee_id, start_date, end_date):
        return cls.base_queryset().filter(
            employee_id=employee_id, date__gte=start_date, date__lte=end_date
        ).order_by("date")

    @classmethod
    def monthly_summary_counts(cls, employee_id, start_date, end_date):
        """Returns counts per status — used by Payroll to compute attendance-based
        deductions without Payroll needing to know Attendance's table shape."""
        from django.db.models import Count
        qs = cls.for_employee_in_range(employee_id, start_date, end_date)
        return {row["status"]: row["count"] for row in qs.values("status").annotate(count=Count("id"))}
