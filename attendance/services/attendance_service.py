from django.utils import timezone

from common.services.base import BaseService
from attendance.models import AttendanceRecord
from attendance.validators.attendance_validators import AttendanceValidator
from attendance.queries.attendance_queries import AttendanceQuery
from attendance.utils.overtime import compute_overtime_minutes


class AttendanceService(BaseService):

    def check_in(self, employee) -> AttendanceRecord:
        today = timezone.now().date()
        existing = AttendanceQuery.for_employee_on(employee.id, today)
        AttendanceValidator.validate_check_in(existing)

        if existing:
            existing.check_in = timezone.now()
            existing.save(update_fields=["check_in"])
            return existing

        return AttendanceRecord.objects.create(
            employee=employee, date=today, check_in=timezone.now(),
            status=AttendanceRecord.Status.PRESENT,
        )

    def check_out(self, employee) -> AttendanceRecord:
        today = timezone.now().date()
        record = AttendanceQuery.for_employee_on(employee.id, today)
        AttendanceValidator.validate_check_out(record)

        record.check_out = timezone.now()
        record.overtime_minutes = compute_overtime_minutes(record.check_in, record.check_out)
        record.save(update_fields=["check_out", "overtime_minutes"])
        return record

    def mark_on_leave(self, employee, date_) -> AttendanceRecord:
        """Called by LeaveService (via an explicit cross-service call, not a
        signal) when a leave request is approved for a date within the
        current period, so Attendance and Leave never disagree about a day's status."""
        record, _ = AttendanceRecord.objects.update_or_create(
            employee=employee, date=date_,
            defaults={"status": AttendanceRecord.Status.ON_LEAVE},
        )
        return record
