import datetime
from django.core.exceptions import ValidationError

def validate_salary_not_negative(value):
    if value is not None and value < 0:
        raise ValidationError("Salary cannot be negative.")

def validate_joining_date_not_in_future(value):
    if value and value > datetime.date.today():
        raise ValidationError("Joining date cannot be in the future.")

def validate_image_5mb(file):
    import os
    from PIL import Image
    max_size = 5 * 1024 * 1024
    if file.size > max_size:
        raise ValidationError("Maximum image size is 5 MB.")
    
    ext = os.path.splitext(file.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png']
    if ext not in valid_extensions:
        raise ValidationError("Only JPG, JPEG, and PNG images are allowed.")
    
    try:
        img = Image.open(file)
        img.verify()
        if img.format not in ['JPEG', 'PNG']:
            raise ValidationError("Unsupported image format. Must be JPEG or PNG.")
    except Exception:
        raise ValidationError("Invalid image file or corrupted.")
    return file

def validate_pdf_5mb(file):
    import os
    max_size = 5 * 1024 * 1024
    if file.size > max_size:
        raise ValidationError("Maximum document size is 5 MB.")
    
    ext = os.path.splitext(file.name)[1].lower()
    if ext != '.pdf':
        raise ValidationError("Only PDF files are allowed.")
    return file

