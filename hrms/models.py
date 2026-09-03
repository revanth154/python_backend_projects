"""
HRMS core models.

Design notes
------------
- All money fields use DecimalField (never Float) for payroll accuracy.
- All "point in time" business constraints (one attendance per employee per
  day, one payroll run per employee per month, one active asset assignment
  per asset) are enforced at the DATABASE level via UniqueConstraint /
  CheckConstraint, not just in serializer/view validation. Application-level
  validation is still recommended for a nicer HTTP 400 vs a raw IntegrityError,
  but the DB is the source of truth.
- Indexes are added deliberately (see DATABASE_INDEX_REPORT.md for the
  justification of every single one) rather than "index everything".
"""

from django.conf import settings
from django.db import models
from django.db.models import Q, CheckConstraint, UniqueConstraint


# ---------------------------------------------------------------------------
# Organisation
# ---------------------------------------------------------------------------

class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=10, unique=True)

    class Meta:
        db_table = "department"

    def __str__(self):
        return self.name


class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ON_LEAVE = "on_leave", "On Leave"
        TERMINATED = "terminated", "Terminated"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="employee"
    )
    employee_code = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="employees"
    )
    designation = models.CharField(max_length=100)
    manager = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="direct_reports",
    )
    date_joined = models.DateField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )

    class Meta:
        db_table = "employee"
        indexes = [
            # Employee list screens almost always filter "active employees in
            # department X" -> composite index matches that filter exactly.
            models.Index(fields=["department", "status"], name="idx_emp_dept_status"),
            # Manager -> direct reports org-chart lookups.
            models.Index(fields=["manager"], name="idx_emp_manager"),
        ]

    def __str__(self):
        return f"{self.employee_code} - {self.user.get_full_name()}"


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        HALF_DAY = "half_day", "Half Day"
        WORK_FROM_HOME = "wfh", "Work From Home"
        HOLIDAY = "holiday", "Holiday"

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="attendance_records"
    )
    date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)

    class Meta:
        db_table = "attendance"
        constraints = [
            # Business rule: "One employee + one date = one attendance"
            UniqueConstraint(fields=["employee", "date"], name="uq_attendance_emp_date"),
            # check_out can never be before check_in (when both are set).
            CheckConstraint(
                condition=Q(check_out__isnull=True)
                | Q(check_in__isnull=True)
                | Q(check_out__gte=models.F("check_in")),
                name="ck_attendance_checkout_after_checkin",
            ),
        ]
        indexes = [
            # Attendance % and "recent attendance" queries always filter by
            # employee and order/range-filter by date.
            models.Index(fields=["employee", "date"], name="idx_att_emp_date"),
            # Daily attendance dashboards filter by date + status across all employees.
            models.Index(fields=["date", "status"], name="idx_att_date_status"),
        ]

    def __str__(self):
        return f"{self.employee_id} - {self.date} - {self.status}"


# ---------------------------------------------------------------------------
# Leave
# ---------------------------------------------------------------------------

class Leave(models.Model):
    class LeaveType(models.TextChoices):
        CASUAL = "casual", "Casual"
        SICK = "sick", "Sick"
        EARNED = "earned", "Earned"
        UNPAID = "unpaid", "Unpaid"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leaves")
    leave_type = models.CharField(max_length=20, choices=LeaveType.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    applied_on = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(
        Employee, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="leaves_approved",
    )

    class Meta:
        db_table = "leave"
        constraints = [
            CheckConstraint(condition=Q(end_date__gte=models.F("start_date")), name="ck_leave_end_after_start"),
        ]
        indexes = [
            # "Pending leave" / "leave count this year" queries filter on
            # employee + status, occasionally + date range.
            models.Index(fields=["employee", "status"], name="idx_leave_emp_status"),
            models.Index(fields=["status", "start_date"], name="idx_leave_status_start"),
        ]

    def __str__(self):
        return f"{self.employee_id} {self.leave_type} {self.start_date}-{self.end_date}"


# ---------------------------------------------------------------------------
# Payroll
# ---------------------------------------------------------------------------

class Payroll(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="payrolls")
    # Always the 1st of the month; represents "which payroll month" this run is for.
    month = models.DateField()
    basic = models.DecimalField(max_digits=12, decimal_places=2)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=12, decimal_places=2)
    generated_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payroll"
        constraints = [
            # Business rule: "One employee + one payroll month = one payroll"
            UniqueConstraint(fields=["employee", "month"], name="uq_payroll_emp_month"),
            CheckConstraint(condition=Q(net_salary__gte=0), name="ck_payroll_net_non_negative"),
            CheckConstraint(condition=Q(basic__gt=0), name="ck_payroll_basic_positive"),
        ]
        indexes = [
            # "Latest salary" queries: filter by employee, order by month desc.
            models.Index(fields=["employee", "-month"], name="idx_payroll_emp_month_desc"),
        ]

    def __str__(self):
        return f"{self.employee_id} - {self.month:%Y-%m}"


# ---------------------------------------------------------------------------
# Performance
# ---------------------------------------------------------------------------

class Performance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="performance_reviews")
    review_period = models.CharField(max_length=20)  # e.g. "2026-Q2"
    rating = models.DecimalField(max_digits=3, decimal_places=1)  # 0.0 - 5.0
    reviewed_by = models.ForeignKey(
        Employee, null=True, on_delete=models.SET_NULL, related_name="reviews_given"
    )
    reviewed_on = models.DateField()

    class Meta:
        db_table = "performance"
        constraints = [
            UniqueConstraint(fields=["employee", "review_period"], name="uq_perf_emp_period"),
            CheckConstraint(
                condition=Q(rating__gte=0) & Q(rating__lte=5), name="ck_perf_rating_range"
            ),
        ]
        indexes = [
            # "Latest performance rating" queries: filter by employee, order by
            # reviewed_on desc.
            models.Index(fields=["employee", "-reviewed_on"], name="idx_perf_emp_reviewed_desc"),
        ]

    def __str__(self):
        return f"{self.employee_id} - {self.review_period} - {self.rating}"


# ---------------------------------------------------------------------------
# Projects / Tasks
# ---------------------------------------------------------------------------

class Project(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        ACTIVE = "active", "Active"
        ON_HOLD = "on_hold", "On Hold"
        COMPLETED = "completed", "Completed"

    name = models.CharField(max_length=150)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="projects")

    class Meta:
        db_table = "project"
        indexes = [
            models.Index(fields=["status"], name="idx_project_status"),
        ]

    def __str__(self):
        return self.name


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "To Do"
        IN_PROGRESS = "in_progress", "In Progress"
        DONE = "done", "Done"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tasks")
    assigned_to = models.ForeignKey(
        Employee, on_delete=models.SET_NULL, null=True, related_name="tasks"
    )
    title = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
    due_date = models.DateField()
    completed_on = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "task"
        indexes = [
            # "Overdue tasks" queries filter assigned_to + status + due_date range.
            models.Index(fields=["assigned_to", "status", "due_date"], name="idx_task_emp_status_due"),
        ]

    def __str__(self):
        return self.title


# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

class Asset(models.Model):
    tag = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)

    class Meta:
        db_table = "asset"

    def __str__(self):
        return f"{self.tag} - {self.name}"


class AssetAssignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="assignments")
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="asset_assignments")
    assigned_on = models.DateField()
    returned_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "asset_assignment"
        constraints = [
            # Business rule: "One asset = one active assignment".
            # A partial unique index: only one row per asset where is_active=True
            # is allowed. Historical (returned) assignments are unrestricted.
            UniqueConstraint(
                fields=["asset"],
                condition=Q(is_active=True),
                name="uq_asset_single_active_assignment",
            ),
            CheckConstraint(
                condition=Q(returned_on__isnull=True) | Q(returned_on__gte=models.F("assigned_on")),
                name="ck_asset_returned_after_assigned",
            ),
        ]
        indexes = [
            models.Index(fields=["employee", "is_active"], name="idx_assetassign_emp_active"),
        ]

    def __str__(self):
        return f"{self.asset_id} -> {self.employee_id} ({'active' if self.is_active else 'returned'})"


# ---------------------------------------------------------------------------
# Audit Log
# ---------------------------------------------------------------------------

class AuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="audit_logs"
    )
    action = models.CharField(max_length=20)  # create/update/delete
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=50)
    changes = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_log"
        indexes = [
            # Audit trail for one record: "show history of Employee #42".
            models.Index(fields=["model_name", "object_id"], name="idx_audit_model_object"),
            # Recent activity feed, newest first.
            models.Index(fields=["-timestamp"], name="idx_audit_timestamp_desc"),
        ]

    def __str__(self):
        return f"{self.action} {self.model_name}#{self.object_id} @ {self.timestamp}"
