from django.urls import path, include, re_path
from rest_framework.routers import DefaultRouter

from api.v1.views import (
    EmployeeViewSet,
    DepartmentViewSet,
    AuditLogViewSet,
    UserViewSet,
    PayrollViewSet,
    AttendanceViewSet,
    RawSQLReportsView,
    DashboardStatsView,
    EmployeeVerificationView
)
from accounts.urls import api_urlpatterns as accounts_api_urls
from accounts.views import ProfileView, APILoginView
from documents.views import EmployeeDocumentViewSet
from reports.views import GeneratedReportViewSet

router = DefaultRouter()
router.register('employees', EmployeeViewSet, basename='employee-v1')
router.register('departments', DepartmentViewSet, basename='department-v1')
router.register('audit-logs', AuditLogViewSet, basename='audit-log-v1')
router.register('users', UserViewSet, basename='user-v1')
router.register('payroll', PayrollViewSet, basename='payroll-v1')
router.register('attendance', AttendanceViewSet, basename='attendance-v1')
router.register('documents', EmployeeDocumentViewSet, basename='document-v1')
router.register('reports', GeneratedReportViewSet, basename='report-v1')

urlpatterns = [
    path('auth/login/', APILoginView.as_view(), name='login-v1'),
    path('auth/', include(accounts_api_urls)),
    path('profile/', ProfileView.as_view(), name='profile-v1'),
    path('dashboard/stats/', DashboardStatsView.as_view(), name='dashboard-stats-v1'),
    path('employees/<str:employee_id>/verify/', EmployeeVerificationView.as_view(), name='employee-verify'),
    re_path(r'^reports/(?P<report_type>top-salaries|department-summary|monthly-payroll|attendance-summary)/$', RawSQLReportsView.as_view(), name='reports-v1'),
    path('', include(router.urls)),
]

