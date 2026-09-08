"""
employees/signals.py
=====================

Task 3 — Cache Invalidation.

Flow implemented here (mirrors the ticket's diagram):

    Employee Dashboard
          |
       Cached
          |
    Employee updated  -----> post_save/post_delete signal fires
          |
    Invalidate Cache   -----> matching cache keys deleted via
          |                   core.cache_utils.cache_delete /
          |                   invalidation registries
    Fresh data generated -----> next GET is a cache miss, rebuilds
                                 from PostgreSQL, re-populates cache
"""

import logging

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from core.cache_utils import cache_delete, default_registry, stats_registry

from .models import Attendance, Department, Designation, Employee, LeavePolicy, LeaveRequest, Payroll

logger = logging.getLogger("employees")


# ---------------------------------------------------------------------------
# Department changes -> invalidate department list + dashboard stats
# (dashboard stats include department headcount breakdowns).
# ---------------------------------------------------------------------------
@receiver([post_save, post_delete], sender=Department)
def invalidate_department_cache(sender, instance, **kwargs):
    cache_delete("dept:list:v1", alias="default")
    stats_registry.invalidate_tag("dashboard:stats", alias="stats")
    logger.info("Invalidated department + dashboard cache (Department id=%s)", instance.pk)


@receiver([post_save, post_delete], sender=Designation)
def invalidate_designation_cache(sender, instance, **kwargs):
    cache_delete("designation:list:v1", alias="default")
    logger.info("Invalidated designation cache (Designation id=%s)", instance.pk)


# ---------------------------------------------------------------------------
# Employee updates -> invalidate that employee's dashboard tile, the global
# employee-statistics aggregate, and dashboard stats.
# ---------------------------------------------------------------------------
@receiver([post_save, post_delete], sender=Employee)
def invalidate_employee_cache(sender, instance, **kwargs):
    cache_delete(f"employee:dashboard:{instance.pk}", alias="stats")
    cache_delete("employee:stats:v1", alias="stats")
    stats_registry.invalidate_tag("dashboard:stats", alias="stats")
    logger.info("Invalidated employee + dashboard cache (Employee id=%s)", instance.pk)


# ---------------------------------------------------------------------------
# Leave approval -> invalidate that employee's attendance/leave-linked
# summaries and the org-wide dashboard (pending-leave counts live there).
# ---------------------------------------------------------------------------
@receiver(post_save, sender=LeaveRequest)
def invalidate_leave_cache(sender, instance, created, **kwargs):
    cache_delete(f"attendance:summary:{instance.employee_id}", alias="stats")
    stats_registry.invalidate_tag("dashboard:stats", alias="stats")
    logger.info(
        "Invalidated attendance/dashboard cache after leave status change "
        "(LeaveRequest id=%s employee=%s status=%s)",
        instance.pk,
        instance.employee_id,
        instance.status,
    )


@receiver([post_save, post_delete], sender=LeavePolicy)
def invalidate_leave_policy_cache(sender, instance, **kwargs):
    cache_delete("leave:policy:list:v1", alias="default")
    logger.info("Invalidated leave policy cache (LeavePolicy id=%s)", instance.pk)


@receiver([post_save, post_delete], sender=Attendance)
def invalidate_attendance_cache(sender, instance, **kwargs):
    cache_delete(f"attendance:summary:{instance.employee_id}", alias="stats")
    logger.info("Invalidated attendance summary cache (Employee id=%s)", instance.employee_id)


# ---------------------------------------------------------------------------
# Payroll updates -> Payroll itself is NEVER cached (Task 6), but a payroll
# change can affect dashboard aggregates like "total payroll cost this
# month" if such a metric is ever added, so the dashboard cache is still
# invalidated defensively. No payroll *values* ever touch the cache layer.
# ---------------------------------------------------------------------------
@receiver([post_save, post_delete], sender=Payroll)
def invalidate_payroll_dependent_cache(sender, instance, **kwargs):
    stats_registry.invalidate_tag("dashboard:stats", alias="stats")
    logger.info(
        "Payroll changed for employee=%s — dashboard aggregate cache invalidated "
        "(payroll figures themselves are never cached)",
        instance.employee_id,
    )
