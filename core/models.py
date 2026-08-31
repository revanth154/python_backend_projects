"""
Core HR models.

Every model below deliberately demonstrates one or more of:
  - composite indexes (Task 1)
  - check / unique constraints (Task 2)

See POSTGRESQL_OPTIMIZATION_REPORT.md for the reasoning behind each
index/constraint choice and the EXPLAIN ANALYZE evidence that backs it.
"""

from django.db import models
from django.db.models import Q, F, CheckConstraint, UniqueConstraint


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Employee(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="employees"
    )
    salary = models.DecimalField(max_digits=12, decimal_places=2)
    leave_balance = models.DecimalField(max_digits=6, decimal_places=2, default=20)
    date_joined = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            # Task 2: Salary >= 0
            CheckConstraint(
                check=Q(salary__gte=0),
                name="employee_salary_gte_0",
            ),
            CheckConstraint(
                check=Q(leave_balance__gte=0),
                name="employee_leave_balance_gte_0",
            ),
        ]
        indexes = [
            # High-volume lookup pattern: "active employees in department X"
            models.Index(fields=["department", "is_active"], name="idx_emp_dept_active"),
        ]

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        HALF_DAY = "HALF_DAY", "Half Day"
        ON_LEAVE = "ON_LEAVE", "On Leave"

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="attendance_records"
    )
    attendance_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Task 2: one attendance record per employee per day
            UniqueConstraint(
                fields=["employee", "attendance_date"],
                name="uniq_attendance_employee_date",
            ),
        ]
        indexes = [
            # Task 1: composite index — the dominant query pattern is
            # "give me this employee's attendance, most recent first" and
            # "attendance for employee X on date Y" (also covered by the
            # unique constraint's implicit index, but kept explicit here
            # for clarity and because the report analyzes it separately).
            models.Index(
                fields=["employee", "attendance_date"], name="idx_att_emp_date"
            ),
            # Reporting pattern: "everyone who was ABSENT on date Y"
            models.Index(fields=["attendance_date", "status"], name="idx_att_date_status"),
        ]
        ordering = ["-attendance_date"]

    def __str__(self):
        return f"{self.employee} - {self.attendance_date} - {self.status}"


class LeaveRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        CANCELLED = "CANCELLED", "Cancelled"

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="leave_requests"
    )
    start_date = models.DateField()
    end_date = models.DateField()
    days_requested = models.DecimalField(max_digits=5, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # Task 2: End Date >= Start Date
            CheckConstraint(
                check=Q(end_date__gte=F("start_date")),
                name="leaverequest_end_gte_start",
            ),
            CheckConstraint(
                check=Q(days_requested__gt=0),
                name="leaverequest_days_positive",
            ),
        ]
        indexes = [
            # Task 1: composite index for "this employee's pending/approved
            # requests ordered by start date" — the most common dashboard
            # and approval-queue query.
            models.Index(
                fields=["employee", "status", "start_date"],
                name="idx_leave_emp_status_start",
            ),
            # Overlap / calendar queries: "who is on leave between A and B"
            models.Index(fields=["start_date", "end_date"], name="idx_leave_date_range"),
        ]
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.employee} {self.start_date}->{self.end_date} ({self.status})"


class Payroll(models.Model):
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="payroll_records"
    )
    month = models.PositiveSmallIntegerField()  # 1-12
    year = models.PositiveSmallIntegerField()
    base_amount = models.DecimalField(max_digits=12, decimal_places=2)
    bonus = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2)
    is_processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # Task 2: Payroll Month + Year unique per employee
            UniqueConstraint(
                fields=["employee", "month", "year"],
                name="uniq_payroll_employee_month_year",
            ),
            CheckConstraint(check=Q(base_amount__gte=0), name="payroll_base_gte_0"),
            CheckConstraint(check=Q(net_amount__gte=0), name="payroll_net_gte_0"),
            CheckConstraint(
                check=Q(month__gte=1) & Q(month__lte=12), name="payroll_month_range"
            ),
        ]
        indexes = [
            # Task 1: composite index — "this employee's payroll history,
            # newest first" and "everyone's payroll for month/year X"
            # (payroll-run batch queries).
            models.Index(
                fields=["employee", "year", "month"], name="idx_payroll_emp_year_month"
            ),
            models.Index(fields=["year", "month", "is_processed"], name="idx_payroll_run"),
        ]
        ordering = ["-year", "-month"]

    def __str__(self):
        return f"{self.employee} {self.month}/{self.year}"


class Asset(models.Model):
    asset_tag = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.asset_tag} - {self.name}"


class AssetAssignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="asset_assignments"
    )
    assigned_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # Task 2 / Example Problem: an asset can only have ONE active
            # (not-yet-returned) assignment at a time. This is a *partial*
            # unique constraint — it only applies to rows where
            # returned_at IS NULL — which is exactly what prevents two HR
            # users from both successfully assigning the same asset.
            UniqueConstraint(
                fields=["asset"],
                condition=Q(returned_at__isnull=True),
                name="uniq_active_assignment_per_asset",
            ),
        ]
        indexes = [
            models.Index(fields=["employee", "returned_at"], name="idx_assign_emp_active"),
        ]

    def __str__(self):
        return f"{self.asset} -> {self.employee} (returned={self.returned_at})"


class AuditLog(models.Model):
    """High-volume append-only log of who did what, when."""

    user_identifier = models.CharField(max_length=150)
    action = models.CharField(max_length=100)
    table_name = models.CharField(max_length=100)
    record_id = models.CharField(max_length=50, blank=True)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            # Task 1: composite index — the dominant query pattern for an
            # append-only audit table is "recent activity on table X",
            # e.g. WHERE table_name = 'Payroll' ORDER BY created_at DESC.
            models.Index(
                fields=["table_name", "created_at"], name="idx_audit_table_created"
            ),
            models.Index(
                fields=["user_identifier", "created_at"], name="idx_audit_user_created"
            ),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at} {self.user_identifier} {self.action} {self.table_name}"
