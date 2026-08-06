from django.urls import path

from . import views

app_name = 'leave_management'

urlpatterns = [
    # ---- Employee APIs (Module 3) ----
    path('apply/', views.ApplyLeaveView.as_view(), name='apply-leave'),
    path('my-leaves/', views.MyLeavesView.as_view(), name='my-leaves'),
    path('my-balance/', views.MyBalanceView.as_view(), name='my-balance'),
    path('<int:pk>/cancel/', views.CancelLeaveView.as_view(), name='cancel-leave'),

    # ---- Manager APIs (Module 3) ----
    path('pending/', views.PendingLeavesView.as_view(), name='pending-leaves'),
    path('<int:pk>/approve/', views.ApproveLeaveView.as_view(), name='approve-leave'),
    path('<int:pk>/reject/', views.RejectLeaveView.as_view(), name='reject-leave'),

    # ---- HR/Admin APIs (Module 3) ----
    path('', views.AllLeavesView.as_view(), name='all-leaves'),
    path('report/', views.LeaveReportView.as_view(), name='leave-report'),
    path('<int:pk>/final-approve/', views.FinalApproveLeaveView.as_view(), name='final-approve-leave'),

    # ---- Leave Calendar & Dashboard (Module 7) ----
    path('calendar/monthly/', views.MonthlyLeaveCalendarView.as_view(), name='calendar-monthly'),
    path('calendar/team/', views.TeamLeaveCalendarView.as_view(), name='calendar-team'),
    path('calendar/upcoming/', views.UpcomingLeavesView.as_view(), name='calendar-upcoming'),
    path('calendar/on-leave-today/', views.EmployeesOnLeaveTodayView.as_view(), name='calendar-on-leave-today'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),

    # ---- Export Reports (Module 9) ----
    path('export/transactions.csv', views.ExportLeaveTransactionsCSVView.as_view(), name='export-transactions-csv'),
    path(
        'export/history/<str:employee_code>.pdf',
        views.ExportEmployeeLeaveHistoryPDFView.as_view(),
        name='export-employee-history-pdf',
    ),
    path(
        'export/approval-report.pdf',
        views.ExportLeaveApprovalReportPDFView.as_view(),
        name='export-approval-report-pdf',
    ),
    path(
        'export/annual-register.xlsx',
        views.ExportAnnualLeaveRegisterExcelView.as_view(),
        name='export-annual-register-xlsx',
    ),
    path(
        'export/department-summary.xlsx',
        views.ExportDepartmentLeaveSummaryExcelView.as_view(),
        name='export-department-summary-xlsx',
    ),
]
