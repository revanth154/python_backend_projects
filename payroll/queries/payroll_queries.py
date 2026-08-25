from common.queries.base import BaseQuery
from payroll.models import PayrollRun, Payslip


class PayrollRunQuery(BaseQuery):
    model = PayrollRun

    @classmethod
    def base_queryset(cls):
        return PayrollRun.objects.prefetch_related("payslips")


class PayslipQuery(BaseQuery):
    model = Payslip

    @classmethod
    def for_employee(cls, employee_id):
        return Payslip.objects.filter(employee_id=employee_id).select_related("payroll_run").order_by("-payroll_run__period_start")
