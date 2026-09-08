"""
employees/views.py
====================

Implements Task 2/4/5/6.

Every "cacheable" endpoint below follows the same shape:

    1. Build a stable cache key.
    2. Call core.cache_utils.get_or_set_with_fallback(), which:
         - returns the cached value on a hit
         - transparently queries PostgreSQL on a miss OR on any cache
           backend failure (Task 5), and re-populates the cache
    3. Return the data plus an `X-Cache` style field so the API response
       itself is observable during Task 4 performance testing.

Sensitive endpoints (salary, bank details) are implemented at the bottom
and NEVER call the cache layer — see Task 6.
"""

from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from core.cache_utils import get_or_set_with_fallback, stats_registry

from .models import (
    Attendance,
    BankDetail,
    Department,
    Designation,
    Employee,
    LeavePolicy,
    LeaveRequest,
    Payroll,
    PerformanceReview,
)
from .serializers import (
    AttendanceSerializer,
    DepartmentSerializer,
    DesignationSerializer,
    EmployeeSerializer,
    LeavePolicySerializer,
    PerformanceReviewSerializer,
)

# TTLs, in seconds — chosen from the Task 1 classification.
TTL_RARELY_CHANGED = 60 * 60       # 1 hour  (departments, designations)
TTL_LEAVE_POLICY = 60 * 60 * 6     # 6 hours (leave policy)
TTL_PERFORMANCE_SUMMARY = 60 * 30  # 30 min  (performance summary)
TTL_FREQUENTLY_CHANGED = 60 * 2    # 2 min   (employee/dashboard stats)
TTL_ATTENDANCE_SUMMARY = 60 * 5    # 5 min   (attendance summary)


# ---------------------------------------------------------------------------
# 1) Department list — Rarely Changed
# ---------------------------------------------------------------------------
@require_GET
def department_list(request):
    def load_from_db():
        qs = Department.objects.all().order_by("name")
        return DepartmentSerializer(qs, many=True).data

    data, source = get_or_set_with_fallback(
        key="dept:list:v1",
        db_loader=load_from_db,
        timeout=TTL_RARELY_CHANGED,
        alias="default",
    )
    return JsonResponse({"source": source, "count": len(data), "results": data})


# ---------------------------------------------------------------------------
# 2) Designation list — Rarely Changed
# ---------------------------------------------------------------------------
@require_GET
def designation_list(request):
    def load_from_db():
        qs = Designation.objects.all().order_by("level", "title")
        return DesignationSerializer(qs, many=True).data

    data, source = get_or_set_with_fallback(
        key="designation:list:v1",
        db_loader=load_from_db,
        timeout=TTL_RARELY_CHANGED,
        alias="default",
    )
    return JsonResponse({"source": source, "count": len(data), "results": data})


# ---------------------------------------------------------------------------
# 3) Leave policy — Rarely Changed
# ---------------------------------------------------------------------------
@require_GET
def leave_policy_list(request):
    def load_from_db():
        qs = LeavePolicy.objects.all().order_by("-effective_from")
        return LeavePolicySerializer(qs, many=True).data

    data, source = get_or_set_with_fallback(
        key="leave:policy:list:v1",
        db_loader=load_from_db,
        timeout=TTL_LEAVE_POLICY,
        alias="default",
    )
    return JsonResponse({"source": source, "count": len(data), "results": data})


# ---------------------------------------------------------------------------
# 4) Employee statistics (org-wide) — Frequently Changed
# ---------------------------------------------------------------------------
@require_GET
def employee_statistics(request):
    def load_from_db():
        totals = Employee.objects.aggregate(
            total=Count("id"),
            active=Count("id", filter=Q(is_active=True)),
            inactive=Count("id", filter=Q(is_active=False)),
        )
        by_department = list(
            Employee.objects.values("department__name").annotate(count=Count("id")).order_by("-count")
        )
        return {"totals": totals, "by_department": by_department}

    key = "employee:stats:v1"
    data, source = get_or_set_with_fallback(
        key=key, db_loader=load_from_db, timeout=TTL_FREQUENTLY_CHANGED, alias="stats"
    )
    stats_registry.register("dashboard:stats", key)
    return JsonResponse({"source": source, "data": data})


# ---------------------------------------------------------------------------
# 5) Dashboard statistics (composite widget) — Frequently Changed
# ---------------------------------------------------------------------------
@require_GET
def dashboard_statistics(request):
    def load_from_db():
        return {
            "employee_count": Employee.objects.filter(is_active=True).count(),
            "department_count": Department.objects.count(),
            "pending_leave_requests": LeaveRequest.objects.filter(status="pending").count(),
            "attendance_today_present": Attendance.objects.filter(status="present").count(),
        }

    key = "dashboard:stats:v1"
    data, source = get_or_set_with_fallback(
        key=key, db_loader=load_from_db, timeout=TTL_FREQUENTLY_CHANGED, alias="stats"
    )
    stats_registry.register("dashboard:stats", key)
    return JsonResponse({"source": source, "data": data})


# ---------------------------------------------------------------------------
# 6) Attendance summary (per employee) — Frequently Changed
# ---------------------------------------------------------------------------
@require_GET
def attendance_summary(request, employee_id: int):
    def load_from_db():
        qs = Attendance.objects.filter(employee_id=employee_id)
        summary = qs.aggregate(
            present=Count("id", filter=Q(status="present")),
            absent=Count("id", filter=Q(status="absent")),
            leave=Count("id", filter=Q(status="leave")),
        )
        return summary

    data, source = get_or_set_with_fallback(
        key=f"attendance:summary:{employee_id}",
        db_loader=load_from_db,
        timeout=TTL_ATTENDANCE_SUMMARY,
        alias="stats",
    )
    return JsonResponse({"source": source, "employee_id": employee_id, "data": data})


# ---------------------------------------------------------------------------
# 7) Performance summary (per employee) — Rarely Changed (per review cycle)
# ---------------------------------------------------------------------------
@require_GET
def performance_summary(request, employee_id: int):
    def load_from_db():
        qs = PerformanceReview.objects.filter(employee_id=employee_id).order_by("-reviewed_at")
        avg_rating = qs.aggregate(avg=Avg("rating"))["avg"]
        return {
            "average_rating": float(avg_rating) if avg_rating is not None else None,
            "reviews": PerformanceReviewSerializer(qs, many=True).data,
        }

    data, source = get_or_set_with_fallback(
        key=f"performance:summary:{employee_id}",
        db_loader=load_from_db,
        timeout=TTL_PERFORMANCE_SUMMARY,
        alias="default",
    )
    return JsonResponse({"source": source, "employee_id": employee_id, "data": data})


# ---------------------------------------------------------------------------
# Bonus: cached employee list (used by benchmark command as a "typical" list
# endpoint alongside the 7 required categories above).
# ---------------------------------------------------------------------------
@require_GET
def employee_list(request):
    def load_from_db():
        qs = Employee.objects.select_related("department", "designation").filter(is_active=True)
        return EmployeeSerializer(qs, many=True).data

    data, source = get_or_set_with_fallback(
        key="employee:list:active:v1",
        db_loader=load_from_db,
        timeout=TTL_FREQUENTLY_CHANGED,
        alias="stats",
    )
    return JsonResponse({"source": source, "count": len(data), "results": data})


# ---------------------------------------------------------------------------
# TASK 6 — SENSITIVE ENDPOINTS. Deliberately NOT cached. Every request hits
# PostgreSQL directly. Do not "optimize" these by adding cache_get/cache_set
# — CacheGuard will raise SensitiveDataCacheError if you try.
# ---------------------------------------------------------------------------
@require_GET
def payroll_detail(request, employee_id: int):
    try:
        payroll = Payroll.objects.select_related("employee").get(employee_id=employee_id)
    except Payroll.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    return JsonResponse(
        {
            "source": "database_only_never_cached",
            "employee_id": employee_id,
            "monthly_salary": str(payroll.monthly_salary),
            "last_paid_on": str(payroll.last_paid_on) if payroll.last_paid_on else None,
        }
    )


@require_GET
def bank_detail(request, employee_id: int):
    try:
        bank = BankDetail.objects.get(employee_id=employee_id)
    except BankDetail.DoesNotExist:
        return JsonResponse({"error": "not found"}, status=404)
    return JsonResponse(
        {
            "source": "database_only_never_cached",
            "employee_id": employee_id,
            "account_number": bank.account_number,
            "ifsc": bank.ifsc,
        }
    )
