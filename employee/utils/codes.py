"""Employee-code generation — previously duplicated in the serializer AND
in a data-migration script, with two different formats in production data."""
from employee.models import Employee


def generate_employee_code(department_code: str) -> str:
    count = Employee.objects.filter(employee_code__startswith=department_code).count()
    return f"{department_code}-{count + 1:04d}"
