from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    PayrollViewSet,
    SalaryStructureViewSet,
    PayrollRunViewSet,
    PayslipViewSet,
)


router = DefaultRouter()

router.register(
    "payroll",
    PayrollViewSet,
    basename="payroll"
)

router.register(
    "salary-structures",
    SalaryStructureViewSet,
    basename="salary-structure"
)

router.register(
    "payroll-runs",
    PayrollRunViewSet,
    basename="payroll-run"
)

router.register(
    "payslips",
    PayslipViewSet,
    basename="payslip"
)


urlpatterns = [
    path("", include(router.urls)),
]