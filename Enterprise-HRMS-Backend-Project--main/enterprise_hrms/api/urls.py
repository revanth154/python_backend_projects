from django.urls import path, include

urlpatterns = [
    path('auth/', include('accounts.urls')),
    path('employees/', include('employees.urls')),
    path('departments/', include('departments.urls')),
    path('attendance/', include('attendance.urls')),
    path('leaves/', include('leave_management.urls')),
    path('payroll/', include('payroll.urls')),
    path('documents/', include('documents.urls')),
    path('reports/', include('reports.urls')),
    path('audit-logs/', include('audit_logs.urls')),
    path('notifications/', include('notifications.urls')),
    path('dashboard/', include('dashboard.urls')),
]
