import re
import datetime
from django.core.exceptions import ValidationError

def validate_employee_id(value):
    # Enforces EMP prefix followed by 3 to 5 digits (supports EMP001 and EMP00001 formats)
    if not re.match(r'^EMP\d{3,5}$', value):
        raise ValidationError("Employee ID must start with 'EMP' followed by 3 to 5 digits (e.g. EMP00001).")

def validate_phone_digits(value):
    # Enforces exactly 10 digits
    if not re.match(r'^\d{10}$', value):
        raise ValidationError("Phone number must contain exactly 10 digits.")

def validate_salary_not_negative(value):
    if value is not None and value < 0:
        raise ValidationError("Salary cannot be negative.")

def validate_joining_date_not_in_future(value):
    if value and value > datetime.date.today():
        raise ValidationError("Joining date cannot be in the future.")
