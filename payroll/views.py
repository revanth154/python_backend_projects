from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from api.permissions import IsAdmin

from .models import (
    Payroll,
    PayrollRun,
    Payslip,
    SalaryStructure,
)

from .serializers import (
    PayrollSerializer,
    PayrollRunSerializer,
    PayslipSerializer,
    SalaryStructureSerializer,
)

from .services.payroll_service import PayrollService
from .services.pdf_service import PayrollPDFService


class PayrollViewSet(viewsets.ModelViewSet):
    """
    Payroll CRUD APIs
    """

    queryset = Payroll.objects.select_related(
        "employee"
    )

    serializer_class = PayrollSerializer

    permission_classes = [
        IsAdmin,
    ]

    def perform_create(self, serializer):
        """
        Create payroll using service layer.
        """
        PayrollService.create_payroll(
            serializer
        )

    def perform_update(self, serializer):
        """
        Update payroll using service layer.
        """
        PayrollService.update_payroll(
            serializer
        )

    def perform_destroy(self, instance):
        """
        Delete payroll using service layer.
        """
        PayrollService.delete_payroll(
            instance
        )

    @action(
        detail=False,
        methods=["get"],
    )
    def summary(self, request):
        """
        Payroll Summary Dashboard
        """
        return Response(
            PayrollService.payroll_summary(),
            status=status.HTTP_200_OK,
        )


class SalaryStructureViewSet(viewsets.ModelViewSet):
    """
    Salary Structure CRUD APIs
    """

    queryset = SalaryStructure.objects.select_related(
        "employee"
    )

    serializer_class = SalaryStructureSerializer

    permission_classes = [
        IsAdmin,
    ]


class PayrollRunViewSet(viewsets.ModelViewSet):
    """
    Payroll Run APIs
    """

    queryset = PayrollRun.objects.all()

    serializer_class = PayrollRunSerializer

    permission_classes = [
        IsAdmin,
    ]

    def perform_create(self, serializer):

        payroll_run = serializer.save()

        PayrollService.create_payroll_run(
            payroll_run
        )

    @action(
        detail=True,
        methods=["put"],
    )
    def approve(self, request, pk=None):

        payroll_run = self.get_object()

        PayrollService.approve_payroll(
            payroll_run,
            request.user.employee,
        )

        return Response(
            {
                "status": "success",
                "message": "Payroll approved successfully.",
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=["put"],
    )
    def release(self, request, pk=None):

        payroll_run = self.get_object()

        PayrollService.release_payroll(
            payroll_run
        )

        return Response(
            {
                "status": "success",
                "message": "Payroll released successfully.",
            },
            status=status.HTTP_200_OK,
        )


class PayslipViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Payslip APIs
    """

    queryset = Payslip.objects.select_related(
        "employee",
        "payroll_run",
    )

    serializer_class = PayslipSerializer

    permission_classes = [
        IsAdmin,
    ]

    @action(
        detail=True,
        methods=["get"],
    )
    def download(self, request, pk=None):
        """
        Download Payslip PDF.
        """

        payslip = self.get_object()

        return PayrollPDFService.generate_payslip(
            payslip
        )

    @action(
        detail=True,
        methods=["get"],
    )
    def details(self, request, pk=None):
        """
        Payslip Details.
        """

        payslip = self.get_object()

        return Response(
            {
                "employee": payslip.employee.first_name,
                "employee_id": payslip.employee.employee_id,
                "month": payslip.payroll_run.payroll_month,
                "year": payslip.payroll_run.payroll_year,
                "gross_salary": payslip.gross_salary,
                "total_deductions": payslip.total_deductions,
                "net_salary": payslip.net_salary,
                "working_days": payslip.working_days,
                "present_days": payslip.present_days,
                "leave_days": payslip.leave_days,
                "overtime_hours": payslip.overtime_hours,
            },
            status=status.HTTP_200_OK,
        )