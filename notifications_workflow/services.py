"""
Core business logic for the notification & approval workflow engine.
Kept separate from views.py so it can be called directly from other
HRMS modules (Leave, Attendance, Payroll, Recruitment, Performance,
Assets) without going through the REST layer.
"""
from django.db import transaction
from django.utils import timezone

from .models import (
    ApprovalAction,
    ApprovalHistory,
    ApprovalRequest,
    ApprovalStatus,
    ApprovalStep,
    ApprovalWorkflow,
    Notification,
    NotificationTemplate,
)


class NotificationService:
    """Centralized helper for sending in-app notifications from any module."""

    @staticmethod
    def send(user, title=None, message=None, module="general", template_code=None,
              context=None, reference_type=None, reference_id=None):
        template = None
        if template_code:
            template = NotificationTemplate.objects.filter(code=template_code, is_active=True).first()
            if template:
                title, message = template.render(context or {})
                module = template.module
        if not title or not message:
            raise ValueError("title/message are required when no active template is supplied.")
        return Notification.objects.create(
            user=user,
            template=template,
            module=module,
            title=title,
            message=message,
            reference_type=reference_type,
            reference_id=reference_id,
        )

    @staticmethod
    def send_bulk(users, **kwargs):
        return [NotificationService.send(user=u, **kwargs) for u in users]


class WorkflowEngineError(Exception):
    """Raised for any invalid workflow operation (bad state, unauthorized, misconfigured)."""


class WorkflowEngine:
    """Drives multi-level, role-based approval workflows for any HRMS module."""

    @staticmethod
    @transaction.atomic
    def start(workflow: ApprovalWorkflow, requested_by, module, reference_type, reference_id):
        if not workflow.is_active:
            raise WorkflowEngineError("Workflow is not active.")

        first_step = workflow.steps.order_by("step_order").first()
        if not first_step:
            raise WorkflowEngineError("Workflow has no steps configured.")

        existing = ApprovalRequest.objects.filter(
            module=module, reference_type=reference_type, reference_id=reference_id,
            status=ApprovalStatus.PENDING,
        ).exists()
        if existing:
            raise WorkflowEngineError("A pending approval request already exists for this object.")

        approval_request = ApprovalRequest.objects.create(
            workflow=workflow,
            module=module,
            reference_type=reference_type,
            reference_id=reference_id,
            requested_by=requested_by,
            current_step=first_step,
            status=ApprovalStatus.PENDING,
        )
        ApprovalHistory.objects.create(
            request=approval_request,
            step=first_step,
            action=ApprovalAction.STARTED,
            acted_by=requested_by,
            remarks="Approval workflow started.",
        )
        WorkflowEngine._notify_approvers(approval_request, first_step)
        return approval_request

    @staticmethod
    def _notify_approvers(approval_request, step):
        recipients = set()
        if step.approver_user_id:
            recipients.add(step.approver_user)
        if step.approver_role_id:
            recipients.update(step.approver_role.user_set.all())
        for user in recipients:
            NotificationService.send(
                user=user,
                module=approval_request.module,
                title=f"Approval pending: {step.step_name}",
                message=(
                    f"A new {approval_request.module} request "
                    f"(#{approval_request.reference_id}) requires your approval "
                    f"at step '{step.step_name}'."
                ),
                reference_type="ApprovalRequest",
                reference_id=approval_request.id,
            )

    @staticmethod
    def _is_authorized(user, step: ApprovalStep) -> bool:
        if user.is_superuser:
            return True
        if step.approver_user_id and step.approver_user_id == user.id:
            return True
        if step.approver_role_id and step.approver_role.user_set.filter(id=user.id).exists():
            return True
        return False

    @staticmethod
    @transaction.atomic
    def approve(approval_request: ApprovalRequest, acting_user, remarks=""):
        if approval_request.status != ApprovalStatus.PENDING:
            raise WorkflowEngineError("Only pending requests can be approved.")
        step = approval_request.current_step
        if step is None:
            raise WorkflowEngineError("Request has no active step.")
        if not WorkflowEngine._is_authorized(acting_user, step):
            raise WorkflowEngineError("User is not authorized to approve this step.")

        ApprovalHistory.objects.create(
            request=approval_request, step=step, action=ApprovalAction.APPROVED,
            acted_by=acting_user, remarks=remarks,
        )

        next_step = approval_request.workflow.steps.filter(
            step_order__gt=step.step_order
        ).order_by("step_order").first()

        if next_step:
            approval_request.current_step = next_step
            approval_request.status = ApprovalStatus.PENDING
            approval_request.save(update_fields=["current_step", "status", "updated_at"])
            WorkflowEngine._notify_approvers(approval_request, next_step)
        else:
            approval_request.status = ApprovalStatus.APPROVED
            approval_request.current_step = None
            approval_request.completed_at = timezone.now()
            approval_request.save(
                update_fields=["current_step", "status", "completed_at", "updated_at"]
            )
            NotificationService.send(
                user=approval_request.requested_by,
                module=approval_request.module,
                title="Request fully approved",
                message=(
                    f"Your {approval_request.module} request "
                    f"(#{approval_request.reference_id}) has been approved."
                ),
                reference_type="ApprovalRequest",
                reference_id=approval_request.id,
            )
        return approval_request

    @staticmethod
    @transaction.atomic
    def reject(approval_request: ApprovalRequest, acting_user, remarks=""):
        if approval_request.status != ApprovalStatus.PENDING:
            raise WorkflowEngineError("Only pending requests can be rejected.")
        step = approval_request.current_step
        if step is None:
            raise WorkflowEngineError("Request has no active step.")
        if not WorkflowEngine._is_authorized(acting_user, step):
            raise WorkflowEngineError("User is not authorized to reject this step.")

        ApprovalHistory.objects.create(
            request=approval_request, step=step, action=ApprovalAction.REJECTED,
            acted_by=acting_user, remarks=remarks,
        )
        approval_request.status = ApprovalStatus.REJECTED
        approval_request.current_step = None
        approval_request.completed_at = timezone.now()
        approval_request.save(
            update_fields=["current_step", "status", "completed_at", "updated_at"]
        )

        NotificationService.send(
            user=approval_request.requested_by,
            module=approval_request.module,
            title="Request rejected",
            message=(
                f"Your {approval_request.module} request "
                f"(#{approval_request.reference_id}) was rejected at step "
                f"'{step.step_name}'." + (f" Reason: {remarks}" if remarks else "")
            ),
            reference_type="ApprovalRequest",
            reference_id=approval_request.id,
        )
        return approval_request
