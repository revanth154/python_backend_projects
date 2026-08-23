from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="HRMS Backend API",
        default_version="v1",
        description="Enterprise HRMS Backend - REST API documentation",
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    path("admin/", admin.site.urls),

    path("api/v1/auth/", include("apps.authentication.urls")),
    path("api/v1/employees/", include("apps.employees.urls")),
    path("api/v1/departments/", include("apps.departments.urls")),
    path("api/v1/attendance/", include("apps.attendance.urls")),
    path("api/v1/leave/", include("apps.leave.urls")),
    path("api/v1/payroll/", include("apps.payroll.urls")),
    path("api/v1/recruitment/", include("apps.recruitment.urls")),
    path("api/v1/documents/", include("apps.documents.urls")),
    path("api/v1/performance/", include("apps.performance.urls")),
    path("api/v1/assets/", include("apps.assets.urls")),
    path("api/v1/projects/", include("apps.projects.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/dashboard/", include("apps.dashboard.urls")),
    path("api/v1/reports/", include("apps.reports.urls")),

    path("swagger/", schema_view.with_ui("swagger", cache_timeout=0), name="schema-swagger-ui"),
    path("redoc/", schema_view.with_ui("redoc", cache_timeout=0), name="schema-redoc"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
