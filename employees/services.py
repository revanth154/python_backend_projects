from django.db import transaction

from employees.models import Employee
from audit_logs.services import AuditService


class EmployeeService:
    """
    Enterprise Employee Service.
    """

    @staticmethod
    def get_all_employees():
        return Employee.objects.all()

    @staticmethod
    def get_employee_by_id(employee_id):
        return Employee.objects.get(
            employee_id=employee_id
        )

    @staticmethod
    @transaction.atomic
    def create_employee(serializer):

        employee = serializer.save()

        request = serializer.context.get("request")

        if request and request.user.is_authenticated:
            AuditService.create_log(
                user=request.user,
                action="CREATE",
                module="Employee",
                description=f"Employee {employee.employee_id} created.",
            )

        return employee

    @staticmethod
    @transaction.atomic
    def update_employee(serializer):

        employee = serializer.save()

        request = serializer.context.get("request")

        if request and request.user.is_authenticated:
            AuditService.create_log(
                user=request.user,
                action="UPDATE",
                module="Employee",
                description=f"Employee {employee.employee_id} updated.",
            )

        return employee

    @staticmethod
    @transaction.atomic
    def delete_employee(instance, request=None):

        employee_id = instance.employee_id

        instance.delete()

        if request and request.user.is_authenticated:
            AuditService.create_log(
                user=request.user,
                action="DELETE",
                module="Employee",
                description=f"Employee {employee_id} deleted.",
            )

        return True