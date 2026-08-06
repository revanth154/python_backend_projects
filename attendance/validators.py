from datetime import date

from django.core.exceptions import ValidationError

from .models import Attendance


class AttendanceValidator:
    """
    Enterprise Attendance Validations
    """

    @staticmethod
    def validate_attendance_date(attendance_date):
        if attendance_date > date.today():
            raise ValidationError(
                "Attendance date cannot be in the future."
            )

    @staticmethod
    def validate_duplicate_attendance(
        employee,
        attendance_date,
    ):
        if Attendance.objects.filter(
            employee=employee,
            date=attendance_date,
        ).exists():

            raise ValidationError(
                "Attendance already exists for today."
            )

    @staticmethod
    def validate_employee_status(employee):

        if not employee.status:
            raise ValidationError(
                "Inactive employee cannot mark attendance."
            )

    @staticmethod
    def validate_check_out(attendance):

        if attendance.check_out:
            raise ValidationError(
                "Employee already checked out."
            )

    @staticmethod
    def validate_check_in(attendance):

        if attendance.check_in is None:
            raise ValidationError(
                "Employee must check in first."
            )

    @staticmethod
    def validate_time_sequence(
        check_in,
        check_out,
    ):
        if check_out <= check_in:
            raise ValidationError(
                "Check-out time must be greater than check-in time."
            )

    @staticmethod
    def validate_working_hours(hours):

        if hours < 0:
            raise ValidationError(
                "Working hours cannot be negative."
            )

    @staticmethod
    def validate_break_hours(hours):

        if hours < 0:
            raise ValidationError(
                "Break hours cannot be negative."
            )

    @staticmethod
    def validate_overtime(hours):

        if hours < 0:
            raise ValidationError(
                "Overtime cannot be negative."
            )

    @staticmethod
    def validate_payroll_lock(attendance):

        if getattr(attendance, "payroll_generated", False):
            raise ValidationError(
                "Attendance cannot be edited after payroll generation."
            )