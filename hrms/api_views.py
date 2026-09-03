"""
Thin DRF views wiring Task 1 querysets to HTTP endpoints.
Serializer is intentionally simple/generic; swap in DRF ModelSerializers
with explicit fields for production use.
"""

from rest_framework import serializers
from rest_framework.generics import ListAPIView

from . import queries_task1 as q1
from .models import Employee


class EmployeeAnnotatedSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "employee_code", "designation", "department_name", "status",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # Surface any annotated attributes (has_attendance, latest_salary,
        # rating_band, overdue_task_count, etc.) that exist on this instance
        # but aren't declared model fields.
        for attr in (
            "has_attendance", "has_pending_leave",
            "latest_salary", "latest_salary_month",
            "latest_rating", "latest_review_period", "rating_band",
            "has_overdue_task", "overdue_task_count",
        ):
            if hasattr(instance, attr):
                data[attr] = getattr(instance, attr)
        return data


class EmployeesWithNoAttendanceView(ListAPIView):
    serializer_class = EmployeeAnnotatedSerializer

    def get_queryset(self):
        since = self.request.query_params.get("since")
        return q1.employees_with_no_attendance(since=since)


class EmployeesWithPendingLeaveView(ListAPIView):
    serializer_class = EmployeeAnnotatedSerializer

    def get_queryset(self):
        return q1.employees_with_pending_leave()


class EmployeesWithLatestSalaryView(ListAPIView):
    serializer_class = EmployeeAnnotatedSerializer

    def get_queryset(self):
        return q1.employees_with_latest_salary()


class EmployeesWithLatestPerformanceView(ListAPIView):
    serializer_class = EmployeeAnnotatedSerializer

    def get_queryset(self):
        return q1.employees_with_latest_performance_rating_v2()


class EmployeesWithOverdueTasksView(ListAPIView):
    serializer_class = EmployeeAnnotatedSerializer

    def get_queryset(self):
        return q1.employees_with_overdue_tasks()
