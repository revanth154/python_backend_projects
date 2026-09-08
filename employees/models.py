from django.db import models


# ---------------------------------------------------------------------------
# TASK 1 CLASSIFICATION (see README.md / CACHE_STRATEGY for full table)
#
#   Department            -> Rarely Changed   -> CACHE (long TTL, 1h)
#   Designation            -> Rarely Changed   -> CACHE (long TTL, 1h)
#   LeavePolicy             -> Rarely Changed   -> CACHE (long TTL, 6h)
#   Employee stats           -> Frequently Changed -> CACHE (short TTL, 2 min)
#   Dashboard stats           -> Frequently Changed -> CACHE (short TTL, 2 min)
#   Attendance summary          -> Frequently Changed -> CACHE (short TTL, 5 min)
#   Performance summary          -> Rarely Changed (updated per review cycle,
#                                    not per request) -> CACHE (medium TTL, 30 min)
#   Salary / BankDetail / Payroll  -> sensitive -> NEVER CACHED
# ---------------------------------------------------------------------------


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Designation(models.Model):
    title = models.CharField(max_length=100, unique=True)
    level = models.PositiveSmallIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class LeavePolicy(models.Model):
    name = models.CharField(max_length=100)
    annual_leave_days = models.PositiveSmallIntegerField(default=18)
    sick_leave_days = models.PositiveSmallIntegerField(default=10)
    effective_from = models.DateField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Employee(models.Model):
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="employees")
    designation = models.ForeignKey(Designation, on_delete=models.CASCADE, related_name="employees")
    date_joined = models.DateField()
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class LeaveRequest(models.Model):
    STATUS_CHOICES = (("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"))

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="leave_requests")
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    updated_at = models.DateTimeField(auto_now=True)


class Attendance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=15, default="present")

    class Meta:
        unique_together = ("employee", "date")


class PerformanceReview(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="performance_reviews")
    cycle = models.CharField(max_length=20)  # e.g. "2026-H1"
    rating = models.DecimalField(max_digits=3, decimal_places=1)
    reviewed_at = models.DateTimeField(auto_now_add=True)


# ---------------------------------------------------------------------------
# SENSITIVE MODELS — Task 6. These are never read through the cache layer.
# Every view/serializer touching these bypasses core.cache_utils entirely.
# ---------------------------------------------------------------------------
class Payroll(models.Model):
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name="payroll")
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2)
    last_paid_on = models.DateField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)


class BankDetail(models.Model):
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name="bank_detail")
    account_number = models.CharField(max_length=40)
    ifsc = models.CharField(max_length=20)
    updated_at = models.DateTimeField(auto_now=True)
