from django.utils import timezone

from leave_management.models import LeaveStatus


class ApprovalService:

    @staticmethod
    def manager_approve(leave, comments=""):

        leave.status = LeaveStatus.PENDING_HR
        leave.manager_comments = comments
        leave.save()

        return leave

    @staticmethod
    def hr_approve(leave, comments=""):

        leave.status = LeaveStatus.APPROVED
        leave.hr_comments = comments
        leave.approved_at = timezone.now()
        leave.save()

        return leave

    @staticmethod
    def reject(leave, comments=""):

        leave.status = LeaveStatus.REJECTED
        leave.hr_comments = comments
        leave.save()

        return leave