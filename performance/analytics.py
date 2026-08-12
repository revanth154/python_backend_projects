"""
performance/analytics.py

Dashboard and report API views (Modules 7 & 8). Views stay thin: they
gather querysets/report dicts and return them; the heavier data-shaping
work is delegated to reports.py or simple ORM aggregation here.
"""
from django.db.models import Avg
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from . import reports
from .models import PerformanceCycle, PerformanceReview
from .permissions import IsHRUser, get_employee, is_hr


class EmployeePerformanceReportView(APIView):
    permission_classes = [IsHRUser]

    def get(self, request, employee_id, cycle_id):
        from django.apps import apps

        Employee = apps.get_model(*self._employee_app_model())
        employee = get_object_or_404(Employee, pk=employee_id)
        cycle = get_object_or_404(PerformanceCycle, pk=cycle_id)
        data = reports.build_employee_performance_report(employee, cycle)

        fmt = request.query_params.get("export_format")
        if fmt == "csv":
            csv_data = reports.export_as_csv(
                data["goals"], fieldnames=["title", "type", "weightage",
                                           "achievement_percentage", "status"]
            )
            return HttpResponse(csv_data, content_type="text/csv")
        if fmt == "excel":
            xlsx_data = reports.export_as_excel(
                data["goals"], fieldnames=["title", "type", "weightage",
                                            "achievement_percentage", "status"],
                sheet_title="Employee Report",
            )
            return HttpResponse(
                xlsx_data,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        if fmt == "pdf":
            pdf_data = reports.export_as_pdf(
                f"Performance Report - {employee}", data["goals"],
                fieldnames=["title", "type", "weightage", "achievement_percentage", "status"],
            )
            return HttpResponse(pdf_data, content_type="application/pdf")

        return Response(data)

    @staticmethod
    def _employee_app_model():
        from django.conf import settings

        label = getattr(settings, "PERFORMANCE_EMPLOYEE_MODEL", "employees.Employee")
        return label.split(".")


class DepartmentPerformanceReportView(APIView):
    permission_classes = [IsHRUser]

    def get(self, request, department_id, cycle_id):
        from django.apps import apps
        from django.conf import settings

        dept_label = getattr(settings, "PERFORMANCE_DEPARTMENT_MODEL", "employees.Department")
        Department = apps.get_model(*dept_label.split("."))
        department = get_object_or_404(Department, pk=department_id)
        cycle = get_object_or_404(PerformanceCycle, pk=cycle_id)
        data = reports.build_department_performance_report(department, cycle)
        return Response(data)


class CompanyAnalyticsView(APIView):
    permission_classes = [IsHRUser]

    def get(self, request, cycle_id):
        cycle = get_object_or_404(PerformanceCycle, pk=cycle_id)
        data = reports.build_company_analytics(cycle)
        return Response(data)


class DashboardView(APIView):
    """
    GET /api/v1/performance/dashboard/
    Returns: active cycles, pending self/manager/HR reviews, top performers,
    average rating, promotion candidates - scoped to the requester's role.
    """
    def get(self, request):
        employee = get_employee(request)
        reviews_qs = PerformanceReview.objects.all()

        if not is_hr(request):
            if employee is None:
                reviews_qs = reviews_qs.none()
            else:
                reviews_qs = reviews_qs.filter(employee=employee) | reviews_qs.filter(
                    employee__manager_id=employee.id
                )

        active_cycles = PerformanceCycle.objects.filter(
            status=PerformanceCycle.Status.ACTIVE
        )

        data = {
            "active_performance_cycles": list(
                active_cycles.values("id", "cycle_name", "start_date", "end_date")
            ),
            "pending_self_reviews": reviews_qs.filter(
                status=PerformanceReview.Status.PENDING
            ).count(),
            "pending_manager_reviews": reviews_qs.filter(
                status=PerformanceReview.Status.SELF_SUBMITTED
            ).count(),
            "pending_hr_approvals": reviews_qs.filter(
                status=PerformanceReview.Status.MANAGER_REVIEWED
            ).count(),
            "average_rating": reviews_qs.filter(final_rating__isnull=False).aggregate(
                avg=Avg("final_rating")
            )["avg"],
            "top_performers": list(
                reviews_qs.filter(final_rating__isnull=False)
                .order_by("-final_rating")
                .values("employee__id", "final_rating")[:5]
            ),
            "promotion_candidates": list(
                reviews_qs.filter(promotion_recommended=True).values(
                    "employee__id", "final_rating"
                )
            ),
        }
        return Response(data)
