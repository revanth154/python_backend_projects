from django.http import HttpResponse
from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend

from api.permissions import IsAdminOrHR
from api.responses import success_response
from audit_logs.utils import log_action
from .models import Payroll
from .serializers import PayrollSerializer
from .utils import generate_salary_slip_pdf


class PayrollViewSet(viewsets.ModelViewSet):
    queryset = Payroll.objects.select_related('employee').all()
    serializer_class = PayrollSerializer
    permission_classes = [IsAdminOrHR]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['employee', 'month', 'year', 'status']
    search_fields = ['employee__employee_id', 'employee__first_name']
    ordering_fields = ['year', 'month', 'net_salary']

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, 'PAYROLL_GENERATED', f"Payroll generated for {instance.employee.employee_id} ({instance.month}/{instance.year})")

    @action(detail=True, methods=['get'], url_path='salary-slip')
    def salary_slip(self, request, pk=None):
        payroll = self.get_object()
        buffer = generate_salary_slip_pdf(payroll)
        response = HttpResponse(buffer, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="salary_slip_{payroll.employee.employee_id}_{payroll.month}_{payroll.year}.pdf"'
        return response

    @action(detail=False, methods=['get'], url_path='monthly-report')
    def monthly_report(self, request):
        month = request.query_params.get('month')
        year = request.query_params.get('year')
        qs = self.get_queryset()
        if month:
            qs = qs.filter(month=month)
        if year:
            qs = qs.filter(year=year)
        total_net = sum(p.net_salary for p in qs)
        serializer = self.get_serializer(qs, many=True)
        return success_response({
            'count': qs.count(),
            'total_net_salary': total_net,
            'records': serializer.data,
        })
