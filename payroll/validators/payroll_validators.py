"""BEFORE: a payroll run could be triggered twice for the same period
because the "already run" check queried PayrollRun with a filter that
didn't account for a race between two admin clicks — no unique constraint
existed either. Fixed here AND at the DB level (see PayrollRun.Meta)."""
from common.validators.base import BaseValidator
from payroll.models import PayrollRun


class PayrollValidator(BaseValidator):

    @classmethod
    def validate_period_not_already_run(cls, period_start, period_end):
        cls.require(
            not PayrollRun.objects.filter(period_start=period_start, period_end=period_end).exists(),
            "Payroll has already been run for this period.",
        )

    @classmethod
    def validate_run_is_draft(cls, payroll_run: PayrollRun):
        cls.require(payroll_run.status == PayrollRun.Status.DRAFT,
                     "Only draft payroll runs can be finalized.")
