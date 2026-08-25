"""Previously the check-out logic lived directly in the view with a bare
`if not checkin: return HttpResponseBadRequest(...)` — no structured error,
no reuse from the mobile-app API which hit a different view entirely."""
from django.utils import timezone
from common.validators.base import BaseValidator


class AttendanceValidator(BaseValidator):

    @classmethod
    def validate_check_in(cls, existing_record):
        cls.require(existing_record is None or existing_record.check_in is None,
                     "Employee has already checked in today.")

    @classmethod
    def validate_check_out(cls, record):
        cls.require(record is not None and record.check_in is not None,
                     "Employee must check in before checking out.")
        cls.require(record.check_out is None, "Employee has already checked out today.")
        cls.require(timezone.now() > record.check_in, "Check-out time must be after check-in time.")
