import pytest
from django.urls import reverse

from notifications_workflow.models import ApprovalRequest, ApprovalStatus

pytestmark = pytest.mark.django_db


class TestApprovalStartAPI:
    def test_start_workflow(self, api_client, leave_workflow, employee):
        api_client.force_authenticate(user=employee)
        resp = api_client.post(reverse("approval-start"), {
            "workflow_id": leave_workflow.id,
            "module": "leave",
            "reference_type": "LeaveRequest",
            "reference_id": 42,
        })
        assert resp.status_code == 201
        assert resp.data["status"] == ApprovalStatus.PENDING
        assert resp.data["current_step_name"] == "Manager Approval"

    def test_start_workflow_unknown_workflow_404(self, api_client, employee):
        api_client.force_authenticate(user=employee)
        resp = api_client.post(reverse("approval-start"), {
            "workflow_id": 9999, "module": "leave",
            "reference_type": "LeaveRequest", "reference_id": 1,
        })
        assert resp.status_code == 404

    def test_start_requires_authentication(self, api_client, leave_workflow):
        resp = api_client.post(reverse("approval-start"), {
            "workflow_id": leave_workflow.id, "module": "leave",
            "reference_type": "LeaveRequest", "reference_id": 1,
        })
        assert resp.status_code in (401, 403)


class TestApprovalApproveRejectAPI:
    def _start(self, leave_workflow, employee):
        return ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=leave_workflow.steps.first(),
            status=ApprovalStatus.PENDING,
        )

    def test_approve_by_authorized_manager(self, api_client, leave_workflow, employee, manager):
        req = self._start(leave_workflow, employee)
        api_client.force_authenticate(user=manager)
        resp = api_client.put(reverse("approval-approve", kwargs={"pk": req.id}), {"remarks": "ok"})
        assert resp.status_code == 200
        assert resp.data["current_step_name"] == "HR Approval"

    def test_approve_by_unauthorized_user_forbidden(self, api_client, leave_workflow, employee):
        req = self._start(leave_workflow, employee)
        api_client.force_authenticate(user=employee)
        resp = api_client.put(reverse("approval-approve", kwargs={"pk": req.id}), {})
        assert resp.status_code == 400

    def test_approve_unknown_request_404(self, api_client, manager):
        api_client.force_authenticate(user=manager)
        resp = api_client.put(reverse("approval-approve", kwargs={"pk": 99999}), {})
        assert resp.status_code == 404

    def test_reject_by_authorized_manager(self, api_client, leave_workflow, employee, manager):
        req = self._start(leave_workflow, employee)
        api_client.force_authenticate(user=manager)
        resp = api_client.put(reverse("approval-reject", kwargs={"pk": req.id}), {"remarks": "denied"})
        assert resp.status_code == 200
        assert resp.data["status"] == ApprovalStatus.REJECTED

    def test_reject_unknown_request_404(self, api_client, manager):
        api_client.force_authenticate(user=manager)
        resp = api_client.put(reverse("approval-reject", kwargs={"pk": 99999}), {})
        assert resp.status_code == 404


class TestApprovalRequestListAPI:
    def test_employee_sees_only_relevant_requests(self, api_client, leave_workflow, employee, manager):
        ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=leave_workflow.steps.first(),
        )
        other_user_req_owner = manager
        ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=2, requested_by=other_user_req_owner, current_step=leave_workflow.steps.last(),
        )
        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("approval-request-list"))
        assert resp.status_code == 200
        ref_ids = [r["reference_id"] for r in resp.data["results"]]
        assert 1 in ref_ids
        assert 2 not in ref_ids

    def test_staff_sees_all_requests(self, api_client, leave_workflow, employee, manager, staff_user):
        ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=leave_workflow.steps.first(),
        )
        ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=2, requested_by=manager, current_step=leave_workflow.steps.last(),
        )
        api_client.force_authenticate(user=staff_user)
        resp = api_client.get(reverse("approval-request-list"))
        assert resp.status_code == 200
        assert len(resp.data["results"]) == 2


class TestWorkflowManagementPermissions:
    def test_non_staff_cannot_create_workflow(self, api_client, employee):
        api_client.force_authenticate(user=employee)
        resp = api_client.post(reverse("approval-workflow-list"), {
            "name": "New Workflow", "module": "assets",
        })
        assert resp.status_code == 403

    def test_staff_can_create_workflow(self, api_client, staff_user):
        api_client.force_authenticate(user=staff_user)
        resp = api_client.post(reverse("approval-workflow-list"), {
            "name": "Asset Approval", "module": "assets",
        })
        assert resp.status_code == 201

    def test_anyone_authenticated_can_view_workflows(self, api_client, employee, leave_workflow):
        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("approval-workflow-list"))
        assert resp.status_code == 200
