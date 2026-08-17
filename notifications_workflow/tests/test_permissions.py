import pytest
from django.urls import reverse

from notifications_workflow.models import ApprovalRequest, ApprovalStatus, Notification
from notifications_workflow.permissions import CanManageWorkflows, IsApprover, IsNotificationOwner

pytestmark = pytest.mark.django_db


class TestIsNotificationOwner:
    def test_owner_has_permission(self, employee):
        n = Notification.objects.create(user=employee, title="A", message="b")
        perm = IsNotificationOwner()

        class Req:
            user = employee

        assert perm.has_object_permission(Req(), None, n) is True

    def test_non_owner_non_staff_denied(self, employee, manager):
        n = Notification.objects.create(user=employee, title="A", message="b")
        perm = IsNotificationOwner()

        class Req:
            user = manager

        assert perm.has_object_permission(Req(), None, n) is False

    def test_staff_has_permission(self, employee, staff_user):
        n = Notification.objects.create(user=employee, title="A", message="b")
        perm = IsNotificationOwner()

        class Req:
            user = staff_user

        assert perm.has_object_permission(Req(), None, n) is True


class TestIsApprover:
    def test_role_based_approver_authorized(self, leave_workflow, employee, manager):
        req = ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=leave_workflow.steps.first(),
        )
        perm = IsApprover()

        class Req:
            user = manager

        assert perm.has_object_permission(Req(), None, req) is True

    def test_unrelated_user_not_authorized(self, leave_workflow, employee):
        req = ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=leave_workflow.steps.first(),
        )
        perm = IsApprover()

        class Req:
            user = employee

        assert perm.has_object_permission(Req(), None, req) is False

    def test_no_current_step_denied(self, leave_workflow, employee):
        req = ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=None,
            status=ApprovalStatus.APPROVED,
        )
        perm = IsApprover()

        class Req:
            user = employee

        assert perm.has_object_permission(Req(), None, req) is False


class TestCanManageWorkflowsPermissionClass:
    def test_safe_methods_allowed_for_any_authenticated_user(self, employee, rf):
        request = rf.get("/approval/workflows/")
        request.user = employee
        perm = CanManageWorkflows()
        assert perm.has_permission(request, None) is True

    def test_write_methods_require_staff(self, employee, rf):
        request = rf.post("/approval/workflows/")
        request.user = employee
        perm = CanManageWorkflows()
        assert perm.has_permission(request, None) is False

    def test_write_methods_allowed_for_staff(self, staff_user, rf):
        request = rf.post("/approval/workflows/")
        request.user = staff_user
        perm = CanManageWorkflows()
        assert perm.has_permission(request, None) is True


class TestTemplatePermissionsAPI:
    def test_non_staff_cannot_create_template(self, api_client, employee):
        api_client.force_authenticate(user=employee)
        resp = api_client.post(reverse("notification-template-list"), {
            "code": "X", "module": "leave", "event": "X_EVENT",
            "title_template": "T", "message_template": "M",
        })
        assert resp.status_code == 403

    def test_staff_can_create_template(self, api_client, staff_user):
        api_client.force_authenticate(user=staff_user)
        resp = api_client.post(reverse("notification-template-list"), {
            "code": "X", "module": "leave", "event": "X_EVENT",
            "title_template": "T", "message_template": "M",
        })
        assert resp.status_code == 201
