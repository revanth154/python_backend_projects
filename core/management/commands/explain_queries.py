"""
Task 3 — EXPLAIN ANALYZE tooling.

Run this against a populated PostgreSQL database with:

    python manage.py explain_queries

It executes 10 representative production queries with
`EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)`, prints the plan for each, and
writes the combined output to `explain_output.txt` in the project root so
it can be pasted straight into POSTGRESQL_OPTIMIZATION_REPORT.md.

NOTE: plan shape (Index Scan vs Seq Scan) depends heavily on table size
and PostgreSQL's planner statistics (ANALYZE / autovacuum). On a small or
empty table, PostgreSQL will often correctly choose a Seq Scan even when
an index exists, because scanning a tiny table sequentially is cheaper
than an index lookup. Run this against a realistically sized dataset
(tens of thousands of rows per table) to see the index scans kick in —
see `seed_data` in the same command module for a quick way to generate
sample volume.
"""

from django.core.management.base import BaseCommand
from django.db import connection

QUERIES = [
    (
        "1. Attendance for one employee, most recent first "
        "(uses idx_att_emp_date)",
        """
        SELECT * FROM core_attendance
        WHERE employee_id = 1
        ORDER BY attendance_date DESC
        LIMIT 30;
        """,
    ),
    (
        "2. Who was absent on a specific date (uses idx_att_date_status)",
        """
        SELECT employee_id FROM core_attendance
        WHERE attendance_date = '2026-08-01' AND status = 'ABSENT';
        """,
    ),
    (
        "3. One employee's pending leave requests, oldest first "
        "(uses idx_leave_emp_status_start)",
        """
        SELECT * FROM core_leaverequest
        WHERE employee_id = 1 AND status = 'PENDING'
        ORDER BY start_date ASC;
        """,
    ),
    (
        "4. Everyone on leave overlapping a date range "
        "(uses idx_leave_date_range)",
        """
        SELECT employee_id FROM core_leaverequest
        WHERE start_date <= '2026-08-20' AND end_date >= '2026-08-01'
          AND status = 'APPROVED';
        """,
    ),
    (
        "5. One employee's payroll history (uses idx_payroll_emp_year_month)",
        """
        SELECT * FROM core_payroll
        WHERE employee_id = 1
        ORDER BY year DESC, month DESC;
        """,
    ),
    (
        "6. Unprocessed payroll for a given run (uses idx_payroll_run)",
        """
        SELECT id, employee_id FROM core_payroll
        WHERE year = 2026 AND month = 8 AND is_processed = false;
        """,
    ),
    (
        "7. Recent audit log activity on one table "
        "(uses idx_audit_table_created)",
        """
        SELECT * FROM core_auditlog
        WHERE table_name = 'Payroll'
        ORDER BY created_at DESC
        LIMIT 50;
        """,
    ),
    (
        "8. Active employees in one department (uses idx_emp_dept_active)",
        """
        SELECT id, first_name, last_name FROM core_employee
        WHERE department_id = 1 AND is_active = true;
        """,
    ),
    (
        "9. Currently-assigned asset lookup "
        "(uses idx_assign_emp_active + partial unique index)",
        """
        SELECT * FROM core_assetassignment
        WHERE asset_id = 1 AND returned_at IS NULL;
        """,
    ),
    (
        "10. Department payroll cost aggregation (join + Sum + group by)",
        """
        SELECT e.department_id, SUM(p.net_amount) AS total_net
        FROM core_payroll p
        JOIN core_employee e ON e.id = p.employee_id
        WHERE p.year = 2026 AND p.month = 8
        GROUP BY e.department_id
        ORDER BY total_net DESC;
        """,
    ),
]


class Command(BaseCommand):
    help = "Runs EXPLAIN ANALYZE on 10 representative queries and logs the plans."

    def handle(self, *args, **options):
        output_lines = []
        with connection.cursor() as cursor:
            for title, sql in QUERIES:
                self.stdout.write(self.style.MIGRATE_HEADING(title))
                output_lines.append(f"## {title}\n")
                output_lines.append("```sql")
                output_lines.append(sql.strip())
                output_lines.append("```\n")
                try:
                    cursor.execute(
                        "EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT) " + sql
                    )
                    plan_lines = [row[0] for row in cursor.fetchall()]
                    plan_text = "\n".join(plan_lines)
                    self.stdout.write(plan_text)
                    output_lines.append("```")
                    output_lines.append(plan_text)
                    output_lines.append("```\n")
                except Exception as exc:  # noqa: BLE001
                    msg = f"Could not run EXPLAIN for this query: {exc}"
                    self.stdout.write(self.style.WARNING(msg))
                    output_lines.append(f"_{msg}_\n")
                self.stdout.write("")

        with open("explain_output.txt", "w") as f:
            f.write("\n".join(output_lines))

        self.stdout.write(
            self.style.SUCCESS("Wrote combined EXPLAIN ANALYZE output to explain_output.txt")
        )
