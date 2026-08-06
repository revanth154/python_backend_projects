from django.urls import path
from .views import (
    ApplyLeaveView,
    MyLeaveListView,
    MyLeaveBalanceView,
    PendingLeaveView,
    LeaveListView,
    ApproveLeaveView,
    RejectLeaveView,
    FinalApproveLeaveView,
    CancelLeaveView,
    EmployeeLeaveSummaryView,
    DepartmentLeaveReportView,
    LeaveAnalyticsView,
    LeavePDFExportView,
    LeaveExcelExportView,
    LeaveCSVExportView,
    MonthlyLeaveCalendarView,
    TeamLeaveCalendarView,
    EmployeesOnLeaveTodayView,
    UpcomingLeavesView,
)

urlpatterns = [

    # ==========================
    # Employee APIs
    # ==========================

    path(
        "apply/",
        ApplyLeaveView.as_view(),
        name="apply-leave",
    ),

    path(
        "my-leaves/",
        MyLeaveListView.as_view(),
        name="my-leaves",
    ),

    path(
        "my-balance/",
        MyLeaveBalanceView.as_view(),
        name="my-balance",
    ),

    path(
        "<int:pk>/cancel/",
        CancelLeaveView.as_view(),
        name="cancel-leave",
    ),

    # ==========================
    # Manager APIs
    # ==========================

    path(
        "pending/",
        PendingLeaveView.as_view(),
        name="pending-leaves",
    ),

    path(
        "<int:pk>/approve/",
        ApproveLeaveView.as_view(),
        name="approve-leave",
    ),

    path(
        "<int:pk>/reject/",
        RejectLeaveView.as_view(),
        name="reject-leave",
    ),

    # ==========================
    # HR APIs
    # ==========================

    path(
        "",
        LeaveListView.as_view(),
        name="leave-list",
    ),

    path(
        "<int:pk>/final-approve/",
        FinalApproveLeaveView.as_view(),
        name="final-approve-leave",
    ),

    # ==========================
    # Reports
    # ==========================

    path(
        "summary/",
        EmployeeLeaveSummaryView.as_view(),
        name="employee-summary",
    ),

    path(
        "department-report/",
        DepartmentLeaveReportView.as_view(),
        name="department-report",
    ),

    path(
        "analytics/",
        LeaveAnalyticsView.as_view(),
        name="analytics",
    ),

    # ==========================
    # Calendar
    # ==========================

    path(
        "calendar/monthly/",
        MonthlyLeaveCalendarView.as_view(),
        name="monthly-calendar",
    ),

    path(
        "calendar/team/",
        TeamLeaveCalendarView.as_view(),
        name="team-calendar",
    ),

    path(
        "calendar/today/",
        EmployeesOnLeaveTodayView.as_view(),
        name="employees-on-leave",
    ),

    path(
        "calendar/upcoming/",
        UpcomingLeavesView.as_view(),
        name="upcoming-leaves",
    ),

    # ==========================
    # Export
    # ==========================

    path(
        "export/pdf/",
        LeavePDFExportView.as_view(),
        name="export-pdf",
    ),

    path(
        "export/excel/",
        LeaveExcelExportView.as_view(),
        name="export-excel",
    ),

    path(
        "export/csv/",
        LeaveCSVExportView.as_view(),
        name="export-csv",
    ),
]