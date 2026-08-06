import os
from django.core.exceptions import ValidationError
from django.conf import settings


def validate_file_extension(value):
    ext = os.path.splitext(value.name)[1].lower()
    if ext not in settings.ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(f"Unsupported file extension '{ext}'. Allowed: {settings.ALLOWED_DOCUMENT_EXTENSIONS}")


def validate_file_size(value):
    max_size = settings.FILE_UPLOAD_MAX_MEMORY_SIZE
    if value.size > max_size:
        raise ValidationError(f"File too large. Max size is {max_size // (1024*1024)}MB.")


def validate_positive_salary(value):
    if value is None or value <= 0:
        raise ValidationError("Salary must be greater than 0.")


def validate_date_range(start_date, end_date):
    if start_date and end_date and start_date >= end_date:
        raise ValidationError("Start date must be before end date.")
