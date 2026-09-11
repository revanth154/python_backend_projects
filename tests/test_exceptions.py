from hrms.exceptions import (
    AssetAlreadyAssignedError,
    EmployeeNotFoundError,
    HRMSError,
    InsufficientLeaveBalanceError,
    InvalidWorkflowStateError,
    PayrollAlreadyProcessedError,
)


def test_all_custom_exceptions_are_hrms_errors():
    assert issubclass(EmployeeNotFoundError, HRMSError)
    assert issubclass(PayrollAlreadyProcessedError, HRMSError)
    assert issubclass(InsufficientLeaveBalanceError, HRMSError)
    assert issubclass(AssetAlreadyAssignedError, HRMSError)
    assert issubclass(InvalidWorkflowStateError, HRMSError)


def test_employee_not_found_error_message_and_context():
    exc = EmployeeNotFoundError(employee_id=42)
    assert "42" in str(exc)
    assert exc.context["employee_id"] == 42
    assert exc.code == "EMPLOYEE_NOT_FOUND"
    assert exc.http_status == 404


def test_insufficient_leave_balance_error():
    exc = InsufficientLeaveBalanceError(employee_id=1, requested_days=5, available_days=2)
    assert "5" in str(exc) and "2" in str(exc)
    assert exc.to_dict()["error_code"] == "INSUFFICIENT_LEAVE_BALANCE"


def test_invalid_workflow_state_error():
    exc = InvalidWorkflowStateError(
        current_state="APPROVED", attempted_transition="SUBMIT",
        allowed_transitions={"COMPLETED", "CANCELLED"},
    )
    assert "APPROVED" in str(exc)
    assert exc.context["allowed_transitions"] == {"COMPLETED", "CANCELLED"}


def test_hrms_error_can_be_caught_generically():
    caught = False
    try:
        raise AssetAlreadyAssignedError(asset_id=7, assigned_to=3)
    except HRMSError as exc:
        caught = True
        assert exc.to_dict()["details"]["asset_id"] == 7
    assert caught
