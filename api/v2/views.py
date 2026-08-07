import datetime
from django.db.models import Q, F, Count, Sum, Avg, Max, Min, FloatField
from django.db.models.functions import Coalesce
from django.core.cache import cache
from rest_framework import status, permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.views import APIView

from api.v1.views import (
    EmployeeViewSet as EmployeeViewSetV1,
    DepartmentViewSet as DepartmentViewSetV1,
)
from api.v2.serializers import EmployeeSerializerV2, DepartmentSerializerV2
from api.responses import SuccessResponse
from employees.models import Employee, Skill, EmployeeProfile
from departments.models import Department
from payroll.models import Payroll
from attendance.models import Attendance


class EmployeeViewSet(EmployeeViewSetV1):
    serializer_class = EmployeeSerializerV2

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Employee.objects.none()

        # Optimize queries by select_related profile and prefetching skills to avoid N+1 queries
        queryset = Employee.objects.select_related(
            "department", "profile"
        ).prefetch_related("skills")

        if user.role not in ["ADMIN", "HR"]:
            queryset = queryset.filter(employee_id=user.employee_id)

        # Advanced Search/Filter using Q objects (AND, OR, NOT)
        q_filter = Q()

        dept = self.request.query_params.get("department_name")
        if dept:
            q_filter &= Q(department__name__iexact=dept)

        min_salary = self.request.query_params.get("min_salary")
        if min_salary:
            q_filter &= Q(salary__gte=min_salary)

        max_salary = self.request.query_params.get("max_salary")
        if max_salary:
            q_filter &= Q(salary__lte=max_salary)

        status_param = self.request.query_params.get("status")
        if status_param:
            q_filter &= Q(status__iexact=status_param)

        skills = self.request.query_params.get("skills")
        if skills:
            skill_list = [s.strip() for s in skills.split(",") if s.strip()]
            for skill_name in skill_list:
                q_filter &= Q(skills__name__iexact=skill_name)

        exclude_dept = self.request.query_params.get("exclude_department")
        if exclude_dept:
            q_filter &= ~Q(department__name__iexact=exclude_dept)

        search = self.request.query_params.get("search")
        if search:
            search_filter = (
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(employee_id__icontains=search)
                | Q(email__icontains=search)
            )
            q_filter &= search_filter

        queryset = queryset.filter(q_filter)
        return queryset.distinct().order_by("employee_id")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        cache.clear()

        # Note: We rely on the Employee post_save signal to send the welcome email Celery task.

        out_serializer = self.get_serializer(obj)
        return SuccessResponse(
            data=out_serializer.data,
            message="Employee Created Successfully (Welcome Email Queued)",
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save()
        cache.clear()

        out_serializer = self.get_serializer(obj)
        return SuccessResponse(
            data=out_serializer.data, message="Employee Updated Successfully"
        )

    @action(detail=False, methods=["post"], url_path="increment-salaries")
    def increment_salaries(self, request):
        """
        Increase every employee salary by 10%.
        No Python loops allowed. Uses F Expressions.
        """
        if request.user.role not in ["ADMIN", "HR"]:
            return Response(
                {"success": False, "message": "Permission Denied"}, status=403
            )

        count = Employee.objects.update(salary=F("salary") * 1.10)
        cache.clear()
        return SuccessResponse(
            message=f"Successfully incremented salary for {count} employees by 10%"
        )

    @action(detail=False, methods=["get"], url_path="dashboard-stats")
    def dashboard_stats(self, request):
        """
        HR Dashboard statistics.
        Uses Aggregations (Count, Sum, Avg, Max, Min).
        """
        if request.user.role not in ["ADMIN", "HR"]:
            return Response(
                {"success": False, "message": "Permission Denied"}, status=403
            )

        stats = Employee.objects.aggregate(
            total_employees=Count("id"),
            total_salary=Sum("salary"),
            average_salary=Avg("salary"),
            max_salary=Max("salary"),
            min_salary=Min("salary"),
        )
        return SuccessResponse(
            data=stats, message="HR Dashboard statistics fetched successfully"
        )


class DepartmentViewSet(DepartmentViewSetV1):
    serializer_class = DepartmentSerializerV2

    def get_queryset(self):
        # Annotate statistics and optimize with prefetching to avoid N+1 queries
        return (
            Department.objects.annotate(
                employee_count=Count("employee"),
                average_salary=Coalesce(
                    Avg("employee__salary"), 0.0, output_field=FloatField()
                ),
                highest_salary=Coalesce(
                    Max("employee__salary"), 0.0, output_field=FloatField()
                ),
                lowest_salary=Coalesce(
                    Min("employee__salary"), 0.0, output_field=FloatField()
                ),
            )
            .prefetch_related("employee_set")
            .order_by("name")
        )


class ORMReportsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, report_type=None):
        if request.user.role not in ["ADMIN", "HR"]:
            return Response(
                {"success": False, "message": "Permission Denied"}, status=403
            )

        if report_type == "top-salaries":
            data = (
                Employee.objects.select_related("department")
                .order_by("-salary")[:10]
                .values(
                    "employee_id", "first_name", "last_name", "salary", "designation"
                )
            )
            return SuccessResponse(
                data=list(data), message="Top salary report generated successfully"
            )

        elif report_type == "department-summary":
            data = Department.objects.annotate(
                total_employees=Count("employee"),
                average_salary=Coalesce(
                    Avg("employee__salary"), 0.0, output_field=FloatField()
                ),
            ).values("name", "total_employees", "average_salary")

            mapped_data = []
            for item in data:
                mapped_data.append(
                    {
                        "department_name": item["name"],
                        "total_employees": item["total_employees"],
                        "average_salary": float(item["average_salary"]),
                    }
                )
            return SuccessResponse(
                data=mapped_data,
                message="Department summary report generated successfully",
            )

        elif report_type == "monthly-payroll":
            data = (
                Payroll.objects.values("month")
                .annotate(
                    employees_paid=Count("id"),
                    total_paid=Coalesce(
                        Sum("net_salary"), 0.0, output_field=FloatField()
                    ),
                )
                .order_by("-month")
            )

            mapped_data = []
            for item in data:
                mapped_data.append(
                    {
                        "month": item["month"],
                        "employees_paid": item["employees_paid"],
                        "total_paid": float(item["total_paid"]),
                    }
                )
            return SuccessResponse(
                data=mapped_data,
                message="Monthly payroll report generated successfully",
            )

        elif report_type == "attendance-summary":
            data = (
                Attendance.objects.select_related("employee")
                .annotate(
                    employee_id=F("employee__employee_id"),
                    first_name=F("employee__first_name"),
                    last_name=F("employee__last_name"),
                )
                .values("employee_id", "first_name", "last_name", "date", "status")
                .order_by("-date")
            )
            return SuccessResponse(
                data=list(data), message="Attendance report generated successfully"
            )

        elif report_type == "joined-this-month":
            today = datetime.date.today()
            data = Employee.objects.filter(
                joining_date__year=today.year, joining_date__month=today.month
            ).values(
                "employee_id", "first_name", "last_name", "joining_date", "designation"
            )
            return SuccessResponse(
                data=list(data),
                message="Joined this month report generated successfully",
            )

        else:
            return Response(
                {
                    "success": False,
                    "message": "Invalid report type. Choose top-salaries, department-summary, monthly-payroll, attendance-summary, or joined-this-month.",
                },
                status=400,
            )

    def post(self, request, report_type=None):
        if request.user.role not in ["ADMIN", "HR"]:
            return Response(
                {"success": False, "message": "Permission Denied"}, status=403
            )

        from company_portal.tasks.report_tasks import (
            generate_attendance_report,
            generate_department_report,
        )

        if report_type == "attendance-summary":
            month = request.data.get("month")
            task = getattr(generate_attendance_report, "delay")(month)
            return SuccessResponse(
                data={"task_id": task.id},
                message="Attendance report generation queued successfully",
                status=202,
            )
        elif report_type == "department-summary":
            task = getattr(generate_department_report, "delay")()
            return SuccessResponse(
                data={"task_id": task.id},
                message="Department summary report generation queued successfully",
                status=202,
            )
        else:
            return Response(
                {
                    "success": False,
                    "message": "Async PDF generation is only supported for 'attendance-summary' and 'department-summary'.",
                },
                status=400,
            )
