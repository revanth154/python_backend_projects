"""
EmployeeService — owns the Employee onboarding/offboarding use cases end to end.

BEFORE: this logic was split across
  - EmployeeCreateSerializer.create()   (created the Employee + User rows)
  - post_save signal on Employee        (created LeaveBalance + Payroll rows)
  - a view method `send_welcome_email`  (called manually, easy to forget)
which meant three separate places had to be kept in sync, and the signal
fired even for bulk-import scripts that didn't want emails sent.

AFTER: one explicit method, `onboard_employee`, called by the view. The
service composes LeaveService and PayrollService (via their public methods)
rather than reaching into their models directly — each module owns its own
tables.
"""
from django.contrib.auth.models import User
from django.db import transaction

from common.services.base import BaseService
from common.exceptions import BusinessRuleViolation
from employee.models import Employee, Department, Designation
from employee.validators.employee_validators import EmployeeValidator
from employee.utils.codes import generate_employee_code


class EmployeeService(BaseService):

    def onboard_employee(self, *, first_name, last_name, email, department_id,
                          designation_id, manager_id, date_joined, base_salary) -> Employee:
        EmployeeValidator.validate_onboarding(
            department_id=department_id,
            designation_id=designation_id,
            manager_id=manager_id,
            date_joined=date_joined,
            base_salary=base_salary,
        )

        department = Department.objects.get(id=department_id)

        with self.atomic_operation():
            user = User.objects.create(
                first_name=first_name, last_name=last_name,
                email=email, username=email, is_active=True,
            )
            employee = Employee.objects.create(
                employee_code=generate_employee_code(department.code),
                user=user,
                department_id=department_id,
                designation_id=designation_id,
                manager_id=manager_id,
                date_joined=date_joined,
                base_salary=base_salary,
                status=Employee.Status.ACTIVE,
            )

            # Cross-module orchestration happens here, explicitly, instead
            # of via signals — makes the full onboarding sequence readable
            # in one place and easy to unit-test with mocked services.
            from leave.services.leave_service import LeaveService
            from payroll.services.payroll_service import PayrollService
            LeaveService(actor=self.actor).initialize_leave_balances(employee)
            PayrollService(actor=self.actor).initialize_payroll_profile(employee)

        self._send_welcome_email(employee)
        return employee

    def change_status(self, employee: Employee, new_status: str) -> Employee:
        EmployeeValidator.validate_status_transition(employee, new_status)
        employee.status = new_status
        employee.save(update_fields=["status", "updated_at"])
        return employee

    def transfer_department(self, employee: Employee, new_department_id: int, new_designation_id: int) -> Employee:
        designation = Designation.objects.filter(id=new_designation_id, department_id=new_department_id).first()
        if designation is None:
            raise BusinessRuleViolation("Designation does not belong to the target department.")
        employee.department_id = new_department_id
        employee.designation_id = new_designation_id
        employee.save(update_fields=["department", "designation", "updated_at"])
        return employee

    def _send_welcome_email(self, employee: Employee):
        # Wrapped in its own method so it's trivially mockable in tests and
        # can be swapped for an async task (e.g. Celery) without touching
        # the orchestration logic above.
        from django.core.mail import send_mail
        send_mail(
            subject="Welcome aboard",
            message=f"Hi {employee.user.first_name}, your employee code is {employee.employee_code}.",
            from_email=None,
            recipient_list=[employee.user.email],
            fail_silently=True,
        )
