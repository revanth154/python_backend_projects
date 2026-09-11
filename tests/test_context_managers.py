import pytest

from hrms.context_managers import (
    PayrollProcessingLock,
    WorkflowTransaction,
    leave_balance_reservation,
)
from hrms.exceptions import InvalidWorkflowStateError, PayrollAlreadyProcessedError


class FakePayrollRun:
    def __init__(self, status="PENDING"):
        self.id = 1
        self.status = status
        self.processed_on = None


class FakeWorkflowObject:
    def __init__(self, state="DRAFT"):
        self.state = state


class FakeLeaveBalance:
    def __init__(self, available=10.0):
        self.available = available
        self.reserved = 0.0


def test_payroll_lock_marks_completed_on_success():
    run = FakePayrollRun()
    with PayrollProcessingLock(run) as locked_run:
        assert locked_run.status == "PROCESSING"
    assert run.status == "COMPLETED"


def test_payroll_lock_marks_failed_on_exception_and_reraises():
    run = FakePayrollRun()
    with pytest.raises(ValueError):
        with PayrollProcessingLock(run):
            raise ValueError("boom")
    assert run.status == "FAILED"


def test_payroll_lock_refuses_already_completed_run():
    run = FakePayrollRun(status="COMPLETED")
    with pytest.raises(PayrollAlreadyProcessedError):
        with PayrollProcessingLock(run):
            pass


def test_workflow_transaction_commits_on_success():
    obj = FakeWorkflowObject(state="DRAFT")
    with WorkflowTransaction(obj, to_state="SUBMITTED") as txn:
        pass
    assert obj.state == "SUBMITTED"
    assert txn.committed is True


def test_workflow_transaction_rolls_back_on_exception():
    obj = FakeWorkflowObject(state="DRAFT")
    with pytest.raises(RuntimeError):
        with WorkflowTransaction(obj, to_state="SUBMITTED"):
            raise RuntimeError("notification failed")
    assert obj.state == "DRAFT"


def test_workflow_transaction_rejects_invalid_transition():
    obj = FakeWorkflowObject(state="REJECTED")
    with pytest.raises(InvalidWorkflowStateError):
        with WorkflowTransaction(obj, to_state="APPROVED"):
            pass


def test_leave_balance_reservation_commits_on_success():
    balance = FakeLeaveBalance(available=10.0)
    with leave_balance_reservation(balance, days=3):
        assert balance.reserved == 3.0
    assert balance.reserved == 0.0
    assert balance.available == 7.0


def test_leave_balance_reservation_releases_on_failure():
    balance = FakeLeaveBalance(available=10.0)
    with pytest.raises(RuntimeError):
        with leave_balance_reservation(balance, days=3):
            raise RuntimeError("downstream failure")
    assert balance.reserved == 0.0
    assert balance.available == 10.0  # untouched
