import pytest
from django.core.exceptions import ValidationError

from notifications_workflow.models import (
    ApprovalHistory,
    ApprovalRequest,
    ApprovalStatus,
    ApprovalStep,
    Notification,
    NotificationTemplate,
)

pytestmark = pytest.mark.django_db


class TestNotificationModel:
    def test_notification_belongs_to_one_user(self, employee):
        n = Notification.objects.create(user=employee, title="Hi", message="Body", module="leave")
        assert n.user == employee

    def test_mark_read_sets_timestamp(self, employee):
        n = Notification.objects.create(user=employee, title="Hi", message="Body")
        assert n.is_read is False
        assert n.read_at is None
        n.mark_read()
        n.refresh_from_db()
        assert n.is_read is True
        assert n.read_at is not None

    def test_mark_unread_clears_timestamp(self, employee):
        n = Notification.objects.create(user=employee, title="Hi", message="Body", is_read=True)
        n.mark_unread()
        n.refresh_from_db()
        assert n.is_read is False
        assert n.read_at is None

    def test_double_mark_read_is_idempotent(self, employee):
        n = Notification.objects.create(user=employee, title="Hi", message="Body")
        n.mark_read()
        first_read_at = n.read_at
        n.mark_read()
        assert n.read_at == first_read_at


class TestNotificationTemplateModel:
    def test_render_substitutes_context(self):
        template = NotificationTemplate.objects.create(
            code="LEAVE_APPROVED",
            module="leave",
            event="LEAVE_APPROVED",
            title_template="Leave Approved",
            message_template="Hi {name}, your leave was approved.",
        )
        title, message = template.render({"name": "Asha"})
        assert title == "Leave Approved"
        assert message == "Hi Asha, your leave was approved."


class TestApprovalStepModel:
    def test_requires_role_or_user(self, leave_workflow):
        step = ApprovalStep(workflow=leave_workflow, step_order=99, step_name="Bad step")
        with pytest.raises(ValidationError):
            step.save()

    def test_step_ordering(self, leave_workflow):
        steps = list(leave_workflow.steps.order_by("step_order"))
        assert steps[0].step_order == 1
        assert steps[1].step_order == 2


class TestApprovalHistoryImmutability:
    def test_history_cannot_be_edited(self, leave_workflow, employee):
        step = leave_workflow.steps.first()
        request = ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=step,
            status=ApprovalStatus.PENDING,
        )
        history = ApprovalHistory.objects.create(
            request=request, step=step, action="started", acted_by=employee
        )
        history.remarks = "trying to edit"
        with pytest.raises(ValueError):
            history.save()

    def test_history_cannot_be_deleted(self, leave_workflow, employee):
        step = leave_workflow.steps.first()
        request = ApprovalRequest.objects.create(
            workflow=leave_workflow, module="leave", reference_type="LeaveRequest",
            reference_id=1, requested_by=employee, current_step=step,
        )
        history = ApprovalHistory.objects.create(
            request=request, step=step, action="started", acted_by=employee
        )
        with pytest.raises(ValueError):
            history.delete()
