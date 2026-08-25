from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .serializers import PayrollRunSerializer, RunPayrollSerializer
from .queries.payroll_queries import PayrollRunQuery
from .services.payroll_service import PayrollService


class PayrollRunViewSet(viewsets.ViewSet):

    def create(self, request):
        serializer = RunPayrollSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payroll_run = PayrollService(actor=request.user).run_payroll_for_period(**serializer.validated_data)
        return Response(PayrollRunSerializer(payroll_run).data, status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk=None):
        payroll_run = PayrollRunQuery.get_by_id(pk)
        return Response(PayrollRunSerializer(payroll_run).data)

    @action(detail=True, methods=["post"])
    def finalize(self, request, pk=None):
        payroll_run = PayrollRunQuery.get_by_id(pk)
        updated = PayrollService(actor=request.user).finalize_run(payroll_run)
        return Response(PayrollRunSerializer(updated).data)
