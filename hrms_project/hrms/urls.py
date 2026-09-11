from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/", include("employees.urls")),
    path("api/v1/", include("documents.urls")),
    path("api/v1/reports/", include("reports.urls")),
]
