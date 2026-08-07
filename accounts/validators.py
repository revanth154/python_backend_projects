import re
import os
import datetime
from django.core.exceptions import ValidationError
from django.core.validators import validate_email as django_validate_email
from PIL import Image

def validate_profile_image_file(file):
    # 1. Size Check: Maximum 2 MB
    max_size = 2 * 1024 * 1024
    if file.size > max_size:
        raise ValidationError("Maximum file size is 2 MB.")

    # 2. Extension Check
    ext = os.path.splitext(file.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png']
    if ext not in valid_extensions:
        raise ValidationError("Only JPG, JPEG, and PNG files are allowed.")

    # Reject executable or container formats
    rejected_extensions = ['.exe', '.zip', '.js', '.bat']
    if ext in rejected_extensions:
        raise ValidationError(f"Files with extension '{ext}' are rejected for security reasons.")

    # 3. MIME Type Check
    content_type = getattr(file, 'content_type', None)
    if not content_type and hasattr(file, 'file'):
        content_type = getattr(file.file, 'content_type', None)

    if content_type:
        allowed_content_types = ['image/jpeg', 'image/png']
        if content_type not in allowed_content_types:
            raise ValidationError("Invalid MIME type. Only JPEG and PNG images are allowed.")

    # 4. Content Verification (using Pillow)
    try:
        if hasattr(file, 'seek'):
            file.seek(0)
        # Open and check image structure to ensure it's not a renamed malicious payload
        img = Image.open(file)
        img.verify()
        if img.format not in ['JPEG', 'PNG']:
            raise ValidationError("Unsupported image format. Image content must be JPEG or PNG.")
        if hasattr(file, 'seek'):
            file.seek(0)
    except Exception:
        raise ValidationError("Invalid image file or file content is corrupted/malicious.")

    return file


def validate_emp_id(value):
    if not re.match(r'^EMP\d{5}$', value):
        raise ValidationError("Employee ID must start with 'EMP' followed by exactly 5 digits (e.g. EMP00001).")


def validate_phone_10_digits(value):
    if not re.match(r'^\d{10}$', value):
        raise ValidationError("Phone number must contain exactly 10 digits (e.g. 9876543210).")


def validate_salary_positive(value):
    if value is not None and value <= 0:
        raise ValidationError("Salary must be a positive number.")


def validate_joining_date_not_future(value):
    if value and value > datetime.date.today():
        raise ValidationError("Joining date cannot be in the future.")
