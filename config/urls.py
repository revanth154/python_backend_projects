from django.contrib import admin
from django.urls import include, path

from django.conf import settings
from django.conf.urls.static import static

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path("admin/", admin.site.urls),

    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema",
    ),

    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(
            url_name="schema"
        ),
        name="swagger-ui",
    ),

    path(
        "api/v1/auth/",
        include("accounts.urls"),
    ),

    path(
        "api/v1/employees/",
        include("employees.urls"),
    ),

    path(
        "api/v1/departments/",
        include("departments.urls"),
    ),

    path(
        "api/v1/attendance/",
        include("attendance.urls"),
    ),

    path(
        "api/v1/leaves/",
        include("leave_management.urls"),
    ),

    path( "api/v1/payroll/",
        include("payroll.urls"),
    ),

    path(
        "api/v1/documents/",
        include("documents.urls"),
    ),

    path(
        "api/v1/reports/",
        include("reports.urls"),
    ),

    path(
        "api/v1/dashboard/",
        include("dashboard.urls"),
    ),

    path(
        "api/v1/audit-logs/",
        include("audit_logs.urls"),
    ),

    path(
        "api/v1/notifications/",
        include("notifications.urls"),
    ),
    
    path("api/v1/recruitment/", include("recruitment.urls")),

    

]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )