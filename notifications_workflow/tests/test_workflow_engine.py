import pytest

from notifications_workflow.models import (
    ApprovalHistory,
    ApprovalRequest,
    ApprovalStatus,
    Notification,
)
from notifications_workflow.services import WorkflowEngine, WorkflowEngineError

pytestmark = pytest.mark.django_db


class TestWorkflowStart:
    def test_start_creates_pending_request_at_first_step(self, leave_workflow, employee):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        assert req.status == ApprovalStatus.PENDING
        assert req.current_step.step_order == 1
        assert ApprovalHistory.objects.filter(request=req, action="started").exists()

    def test_start_notifies_first_step_approvers(self, leave_workflow, employee, manager):
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        assert Notification.objects.filter(user=manager, module="leave").exists()

    def test_start_rejects_inactive_workflow(self, leave_workflow, employee):
        leave_workflow.is_active = False
        leave_workflow.save()
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.start(
                leave_workflow, requested_by=employee, module="leave",
                reference_type="LeaveRequest", reference_id=1,
            )

    def test_start_rejects_duplicate_pending_request(self, leave_workflow, employee):
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.start(
                leave_workflow, requested_by=employee, module="leave",
                reference_type="LeaveRequest", reference_id=1,
            )


class TestWorkflowApprove:
    def test_approve_moves_to_next_step(self, leave_workflow, employee, manager):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        req = WorkflowEngine.approve(req, manager, remarks="looks good")
        assert req.status == ApprovalStatus.PENDING
        assert req.current_step.step_order == 2

    def test_final_approve_completes_request(self, leave_workflow, employee, manager, hr_head):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        req = WorkflowEngine.approve(req, manager)
        req = WorkflowEngine.approve(req, hr_head)
        assert req.status == ApprovalStatus.APPROVED
        assert req.current_step is None
        assert req.completed_at is not None
        assert Notification.objects.filter(user=employee, title__icontains="fully approved").exists()

    def test_unauthorized_user_cannot_approve(self, leave_workflow, employee):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.approve(req, employee)

    def test_cannot_approve_already_completed_request(self, leave_workflow, employee, manager, hr_head):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        req = WorkflowEngine.approve(req, manager)
        req = WorkflowEngine.approve(req, hr_head)
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.approve(req, hr_head)

    def test_superuser_can_approve_any_step(self, leave_workflow, employee, django_user_model):
        superuser = django_user_model.objects.create_superuser(
            username="root", password="pass1234", email="root@example.com"
        )
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        req = WorkflowEngine.approve(req, superuser)
        assert req.status == ApprovalStatus.PENDING
        assert req.current_step.step_order == 2


class TestWorkflowReject:
    def test_reject_terminates_workflow(self, leave_workflow, employee, manager):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        req = WorkflowEngine.reject(req, manager, remarks="insufficient balance")
        assert req.status == ApprovalStatus.REJECTED
        assert req.current_step is None
        assert req.completed_at is not None

    def test_reject_notifies_requester(self, leave_workflow, employee, manager):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        WorkflowEngine.reject(req, manager, remarks="not eligible")
        assert Notification.objects.filter(user=employee, title__icontains="rejected").exists()

    def test_unauthorized_user_cannot_reject(self, leave_workflow, employee):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.reject(req, employee)

    def test_cannot_reject_already_rejected_request(self, leave_workflow, employee, manager):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        req = WorkflowEngine.reject(req, manager)
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.reject(req, manager)


class TestWorkflowMisconfiguration:
    def test_start_fails_with_no_steps(self, employee, django_user_model):
        from notifications_workflow.models import ApprovalWorkflow

        empty_workflow = ApprovalWorkflow.objects.create(name="Empty", module="assets", is_active=True)
        with pytest.raises(WorkflowEngineError):
            WorkflowEngine.start(
                empty_workflow, requested_by=employee, module="assets",
                reference_type="AssetRequest", reference_id=1,
            )
