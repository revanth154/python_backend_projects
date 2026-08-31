import django.db.models.deletion
import django.db.models.expressions
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Department",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=100, unique=True)),
            ],
        ),
        migrations.CreateModel(
            name="Asset",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("asset_tag", models.CharField(max_length=50, unique=True)),
                ("name", models.CharField(max_length=150)),
                ("category", models.CharField(blank=True, max_length=100)),
            ],
        ),
        migrations.CreateModel(
            name="Employee",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("first_name", models.CharField(max_length=100)),
                ("last_name", models.CharField(max_length=100)),
                ("email", models.EmailField(max_length=254, unique=True)),
                ("salary", models.DecimalField(decimal_places=2, max_digits=12)),
                ("leave_balance", models.DecimalField(decimal_places=2, default=20, max_digits=6)),
                ("date_joined", models.DateField()),
                ("is_active", models.BooleanField(default=True)),
                (
                    "department",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="employees",
                        to="core.department",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="Attendance",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("attendance_date", models.DateField()),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("PRESENT", "Present"),
                            ("ABSENT", "Absent"),
                            ("HALF_DAY", "Half Day"),
                            ("ON_LEAVE", "On Leave"),
                        ],
                        max_length=10,
                    ),
                ),
                ("check_in", models.TimeField(blank=True, null=True)),
                ("check_out", models.TimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "employee",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="attendance_records",
                        to="core.employee",
                    ),
                ),
            ],
            options={"ordering": ["-attendance_date"]},
        ),
        migrations.CreateModel(
            name="LeaveRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
                ("days_requested", models.DecimalField(decimal_places=2, max_digits=5)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("PENDING", "Pending"),
                            ("APPROVED", "Approved"),
                            ("REJECTED", "Rejected"),
                            ("CANCELLED", "Cancelled"),
                        ],
                        default="PENDING",
                        max_length=10,
                    ),
                ),
                ("reason", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("decided_at", models.DateTimeField(blank=True, null=True)),
                (
                    "employee",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="leave_requests",
                        to="core.employee",
                    ),
                ),
            ],
            options={"ordering": ["-start_date"]},
        ),
        migrations.CreateModel(
            name="Payroll",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("month", models.PositiveSmallIntegerField()),
                ("year", models.PositiveSmallIntegerField()),
                ("base_amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("bonus", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("deductions", models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ("net_amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("is_processed", models.BooleanField(default=False)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "employee",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="payroll_records",
                        to="core.employee",
                    ),
                ),
            ],
            options={"ordering": ["-year", "-month"]},
        ),
        migrations.CreateModel(
            name="AssetAssignment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("assigned_at", models.DateTimeField(auto_now_add=True)),
                ("returned_at", models.DateTimeField(blank=True, null=True)),
                (
                    "asset",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="assignments",
                        to="core.asset",
                    ),
                ),
                (
                    "employee",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="asset_assignments",
                        to="core.employee",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False)),
                ("user_identifier", models.CharField(max_length=150)),
                ("action", models.CharField(max_length=100)),
                ("table_name", models.CharField(max_length=100)),
                ("record_id", models.CharField(blank=True, max_length=50)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        # ------------------------------------------------------------
        # Composite indexes (Task 1)
        # ------------------------------------------------------------
        migrations.AddIndex(
            model_name="employee",
            index=models.Index(fields=["department", "is_active"], name="idx_emp_dept_active"),
        ),
        migrations.AddIndex(
            model_name="attendance",
            index=models.Index(fields=["employee", "attendance_date"], name="idx_att_emp_date"),
        ),
        migrations.AddIndex(
            model_name="attendance",
            index=models.Index(fields=["attendance_date", "status"], name="idx_att_date_status"),
        ),
        migrations.AddIndex(
            model_name="leaverequest",
            index=models.Index(
                fields=["employee", "status", "start_date"], name="idx_leave_emp_status_start"
            ),
        ),
        migrations.AddIndex(
            model_name="leaverequest",
            index=models.Index(fields=["start_date", "end_date"], name="idx_leave_date_range"),
        ),
        migrations.AddIndex(
            model_name="payroll",
            index=models.Index(
                fields=["employee", "year", "month"], name="idx_payroll_emp_year_month"
            ),
        ),
        migrations.AddIndex(
            model_name="payroll",
            index=models.Index(
                fields=["year", "month", "is_processed"], name="idx_payroll_run"
            ),
        ),
        migrations.AddIndex(
            model_name="assetassignment",
            index=models.Index(fields=["employee", "returned_at"], name="idx_assign_emp_active"),
        ),
        migrations.AddIndex(
            model_name="auditlog",
            index=models.Index(
                fields=["table_name", "created_at"], name="idx_audit_table_created"
            ),
        ),
        migrations.AddIndex(
            model_name="auditlog",
            index=models.Index(
                fields=["user_identifier", "created_at"], name="idx_audit_user_created"
            ),
        ),
        # ------------------------------------------------------------
        # Constraints (Task 2)
        # ------------------------------------------------------------
        migrations.AddConstraint(
            model_name="employee",
            constraint=models.CheckConstraint(
                check=models.Q(("salary__gte", 0)), name="employee_salary_gte_0"
            ),
        ),
        migrations.AddConstraint(
            model_name="employee",
            constraint=models.CheckConstraint(
                check=models.Q(("leave_balance__gte", 0)), name="employee_leave_balance_gte_0"
            ),
        ),
        migrations.AddConstraint(
            model_name="attendance",
            constraint=models.UniqueConstraint(
                fields=["employee", "attendance_date"], name="uniq_attendance_employee_date"
            ),
        ),
        migrations.AddConstraint(
            model_name="leaverequest",
            constraint=models.CheckConstraint(
                check=models.Q(("end_date__gte", django.db.models.expressions.F("start_date"))),
                name="leaverequest_end_gte_start",
            ),
        ),
        migrations.AddConstraint(
            model_name="leaverequest",
            constraint=models.CheckConstraint(
                check=models.Q(("days_requested__gt", 0)), name="leaverequest_days_positive"
            ),
        ),
        migrations.AddConstraint(
            model_name="payroll",
            constraint=models.UniqueConstraint(
                fields=["employee", "month", "year"], name="uniq_payroll_employee_month_year"
            ),
        ),
        migrations.AddConstraint(
            model_name="payroll",
            constraint=models.CheckConstraint(
                check=models.Q(("base_amount__gte", 0)), name="payroll_base_gte_0"
            ),
        ),
        migrations.AddConstraint(
            model_name="payroll",
            constraint=models.CheckConstraint(
                check=models.Q(("net_amount__gte", 0)), name="payroll_net_gte_0"
            ),
        ),
        migrations.AddConstraint(
            model_name="payroll",
            constraint=models.CheckConstraint(
                check=models.Q(("month__gte", 1), ("month__lte", 12)),
                name="payroll_month_range",
            ),
        ),
        migrations.AddConstraint(
            model_name="assetassignment",
            constraint=models.UniqueConstraint(
                fields=["asset"],
                condition=models.Q(("returned_at__isnull", True)),
                name="uniq_active_assignment_per_asset",
            ),
        ),
    ]
