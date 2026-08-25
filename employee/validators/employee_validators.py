"""
Business-rule validation for the Employee module.

Previously scattered: some checks lived in `Employee.clean()`, others were
copy-pasted inside the ViewSet's `create()` and again inside a management
command used for bulk imports. Consolidated here so every entry point
(API, admin, script) enforces the same rules.
"""
from datetime import date
from common.validators.base import BaseValidator
from employee.models import Department, Designation, Employee


class EmployeeValidator(BaseValidator):

    @classmethod
    def validate_onboarding(cls, *, department_id, designation_id, manager_id, date_joined, base_salary):
        department = Department.objects.filter(id=department_id).first()
        cls.require(department is not None, "Department does not exist.", field="department_id")

        designation = Designation.objects.filter(id=designation_id).first()
        cls.require(designation is not None, "Designation does not exist.", field="designation_id")
        cls.require(
            designation.department_id == department_id,
            "Designation does not belong to the selected department.",
            field="designation_id",
        )

        if manager_id is not None:
            manager_active = Employee.objects.filter(id=manager_id, status=Employee.Status.ACTIVE).exists()
            cls.require(manager_active, "Manager must be an active employee.", field="manager_id")

        cls.require(date_joined <= date.today(), "Date joined cannot be in the future.", field="date_joined")
        cls.require(base_salary > 0, "Base salary must be greater than zero.", field="base_salary")

    @classmethod
    def validate_status_transition(cls, employee: Employee, new_status: str):
        allowed = {
            Employee.Status.ACTIVE: {Employee.Status.ON_LEAVE, Employee.Status.SUSPENDED, Employee.Status.TERMINATED},
            Employee.Status.ON_LEAVE: {Employee.Status.ACTIVE, Employee.Status.TERMINATED},
            Employee.Status.SUSPENDED: {Employee.Status.ACTIVE, Employee.Status.TERMINATED},
            Employee.Status.TERMINATED: set(),  # terminal state
        }
        cls.require(
            new_status in allowed.get(employee.status, set()),
            f"Cannot transition employee from '{employee.status}' to '{new_status}'.",
            field="status",
        )
