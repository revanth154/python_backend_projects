import pytest
from django.urls import reverse

from notifications_workflow.models import ApprovalRequest, ApprovalStatus, Notification
from notifications_workflow.services import NotificationService, WorkflowEngine

pytestmark = pytest.mark.django_db


class TestPendingApprovalsReport:
    def test_report_counts_pending_by_module(self, api_client, leave_workflow, employee, manager):
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=2,
        )
        api_client.force_authenticate(user=manager)
        resp = api_client.get(reverse("report-pending-approvals"))
        assert resp.status_code == 200
        assert resp.data["total_pending"] == 2

    def test_report_filters_by_module(self, api_client, leave_workflow, employee, manager):
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        api_client.force_authenticate(user=manager)
        resp = api_client.get(reverse("report-pending-approvals") + "?module=payroll")
        assert resp.data["total_pending"] == 0


class TestNotificationSummaryReport:
    def test_own_summary(self, api_client, employee):
        Notification.objects.create(user=employee, title="A", message="b", module="leave")
        Notification.objects.create(user=employee, title="B", message="b", module="leave", is_read=True)
        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("report-notification-summary"))
        assert resp.status_code == 200
        assert resp.data["total_notifications"] == 2
        leave_row = next(r for r in resp.data["summary"] if r["module"] == "leave")
        assert leave_row["total"] == 2
        assert leave_row["unread"] == 1

    def test_non_staff_cannot_view_others_summary(self, api_client, employee, manager):
        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("report-notification-summary") + f"?user_id={manager.id}")
        assert resp.status_code == 403

    def test_staff_can_view_others_summary(self, api_client, staff_user, employee):
        Notification.objects.create(user=employee, title="A", message="b")
        api_client.force_authenticate(user=staff_user)
        resp = api_client.get(reverse("report-notification-summary") + f"?user_id={employee.id}")
        assert resp.status_code == 200
        assert resp.data["total_notifications"] == 1


class TestApprovalTurnaroundReport:
    def test_turnaround_only_counts_completed_requests(self, api_client, leave_workflow, employee, manager, hr_head):
        req = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        api_client.force_authenticate(user=manager)
        resp = api_client.get(reverse("report-approval-turnaround"))
        assert resp.data["completed_requests"] == 0

        WorkflowEngine.approve(req, manager)
        WorkflowEngine.approve(req, hr_head)

        resp = api_client.get(reverse("report-approval-turnaround"))
        assert resp.data["completed_requests"] == 1
        assert resp.data["average_turnaround_hours"] is not None


class TestDashboardAPI:
    def test_dashboard_returns_expected_keys(self, api_client, leave_workflow, employee, manager):
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        Notification.objects.create(user=manager, title="Today", message="b")

        api_client.force_authenticate(user=manager)
        resp = api_client.get(reverse("workflow-dashboard"))
        assert resp.status_code == 200
        for key in ["pending_approvals_for_me", "todays_notifications", "workflow_status", "approval_analytics"]:
            assert key in resp.data

    def test_pending_approvals_for_me_counts_correctly(self, api_client, leave_workflow, employee, manager):
        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        api_client.force_authenticate(user=manager)
        resp = api_client.get(reverse("workflow-dashboard"))
        assert resp.data["pending_approvals_for_me"] == 1

    def test_approval_analytics_totals(self, api_client, leave_workflow, employee, manager, hr_head):
        req1 = WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=1,
        )
        WorkflowEngine.reject(req1, manager)

        WorkflowEngine.start(
            leave_workflow, requested_by=employee, module="leave",
            reference_type="LeaveRequest", reference_id=2,
        )

        api_client.force_authenticate(user=manager)
        resp = api_client.get(reverse("workflow-dashboard"))
        analytics = resp.data["approval_analytics"]
        assert analytics["total_requests"] == 2
        assert analytics["rejected"] == 1
        assert analytics["pending"] == 1


class TestNotificationService:
    def test_send_requires_title_and_message_without_template(self, employee):
        with pytest.raises(ValueError):
            NotificationService.send(user=employee, module="leave")

    def test_send_with_explicit_title_message(self, employee):
        n = NotificationService.send(user=employee, title="Hi", message="Body", module="assets")
        assert n.title == "Hi"
        assert n.module == "assets"

    def test_send_with_template_renders_context(self, employee):
        from notifications_workflow.models import NotificationTemplate

        NotificationTemplate.objects.create(
            code="ASSET_ASSIGNED", module="assets", event="ASSET_ASSIGNED",
            title_template="Asset Assigned", message_template="You were assigned {asset_name}.",
        )
        n = NotificationService.send(
            user=employee, template_code="ASSET_ASSIGNED", context={"asset_name": "Laptop"}
        )
        assert n.title == "Asset Assigned"
        assert n.message == "You were assigned Laptop."
        assert n.module == "assets"

    def test_send_bulk_creates_one_per_user(self, employee, manager):
        results = NotificationService.send_bulk(
            [employee, manager], title="Bulk", message="Body", module="general"
        )
        assert len(results) == 2
        assert Notification.objects.filter(title="Bulk").count() == 2
