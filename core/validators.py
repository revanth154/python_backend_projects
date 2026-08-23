from django.core.exceptions import ValidationError
import re


def validate_phone(value):
    if value and not re.match(r"^\+?\d{7,15}$", value):
        raise ValidationError("Enter a valid phone number.")


def validate_date_range(start_date, end_date):
    if start_date and end_date and start_date > end_date:
        raise ValidationError("start_date cannot be after end_date.")
