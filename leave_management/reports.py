"""
Module 8: Reports & Analytics
Module 9: Export Reports (PDF / Excel / CSV)

Pure functions that take querysets/params and return either data structures
(for JSON API responses) or an HttpResponse containing a file (for exports).
Kept separate from views so they're independently testable and reusable
(e.g. from a scheduled task or management command).
"""
import csv
import io
from collections import defaultdict
from decimal import Decimal

from django.db.models import Count, Sum, Q
from django.http import HttpResponse
from django.utils import timezone

from accounts.models import Employee, Department
from .models import LeaveRequest, LeaveBalance, LeaveType


# --------------------------------------------------------------------- #
# Module 8: Reports & Analytics
# --------------------------------------------------------------------- #
def employee_leave_summary_report(employee, year=None):
    year = year or timezone.now().year
    balances = LeaveBalance.objects.filter(employee=employee, year=year).select_related('leave_type')
    return [
        {
            'leave_type': b.leave_type.code,
            'allocated': b.allocated_days,
            'used': b.used_days,
            'remaining': b.remaining_days,
        }
        for b in balances
    ]


def department_leave_report(department, year=None):
    year = year or timezone.now().year
    employees = Employee.objects.filter(department=department)
    requests = LeaveRequest.objects.filter(employee__in=employees, start_date__year=year)

    total_allocated = LeaveBalance.objects.filter(employee__in=employees, year=year).aggregate(
        total=Sum('allocated_days')
    )['total'] or Decimal('0')
    total_used = LeaveBalance.objects.filter(employee__in=employees, year=year).aggregate(
        total=Sum('used_days')
    )['total'] or Decimal('0')

    utilization_pct = float(total_used) / float(total_allocated) * 100 if total_allocated else 0.0

    return {
        'department': department.name,
        'year': year,
        'total_allocated_days': total_allocated,
        'total_used_days': total_used,
        'utilization_percent': round(utilization_pct, 2),
        'pending_requests': requests.filter(status__in=['PENDING', 'MANAGER_APPROVED']).count(),
        'approved_requests': requests.filter(status='APPROVED').count(),
        'rejected_requests': requests.filter(status='REJECTED').count(),
    }


def most_used_leave_type(year=None):
    year = year or timezone.now().year
    qs = (
        LeaveRequest.objects.filter(start_date__year=year, status='APPROVED')
        .values('leave_type__code', 'leave_type__name')
        .annotate(total_days=Sum('total_days'), request_count=Count('id'))
        .order_by('-total_days')
    )
    return list(qs)


def monthly_leave_trends(year=None):
    year = year or timezone.now().year
    qs = LeaveRequest.objects.filter(start_date__year=year, status='APPROVED')
    trends = defaultdict(lambda: Decimal('0'))
    for req in qs.values('start_date', 'total_days'):
        month = req['start_date'].strftime('%Y-%m')
        trends[month] += req['total_days']
    return [{'month': month, 'total_days': days} for month, days in sorted(trends.items())]


def average_leave_per_employee(year=None):
    year = year or timezone.now().year
    total_used = LeaveBalance.objects.filter(year=year).aggregate(total=Sum('used_days'))['total'] or Decimal('0')
    employee_count = Employee.objects.filter(is_active=True).count()
    if employee_count == 0:
        return Decimal('0')
    return round(Decimal(total_used) / employee_count, 2)


def employees_with_zero_balance(year=None):
    year = year or timezone.now().year
    return Employee.objects.filter(
        leave_balances__year=year, leave_balances__remaining_days__lte=0
    ).distinct()


def company_analytics(year=None):
    year = year or timezone.now().year
    return {
        'year': year,
        'most_used_leave_type': most_used_leave_type(year),
        'monthly_trends': monthly_leave_trends(year),
        'average_leave_per_employee': average_leave_per_employee(year),
        'employees_with_zero_balance': list(
            employees_with_zero_balance(year).values_list('employee_code', flat=True)
        ),
    }


# --------------------------------------------------------------------- #
# Module 9: Export Reports
# --------------------------------------------------------------------- #
def export_leave_transactions_csv(queryset):
    """CSV: Leave Transactions."""
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="leave_transactions.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Employee Code', 'Employee Name', 'Leave Type', 'Start Date', 'End Date',
        'Total Days', 'Status', 'Applied At', 'Approved At',
    ])
    for lr in queryset.select_related('employee__user', 'leave_type'):
        writer.writerow([
            lr.employee.employee_code,
            lr.employee.user.get_full_name() or lr.employee.user.username,
            lr.leave_type.code,
            lr.start_date,
            lr.end_date,
            lr.total_days,
            lr.status,
            lr.applied_at,
            lr.approved_at or '',
        ])
    return response


def export_employee_leave_history_pdf(employee, year=None):
    """PDF: Employee Leave History. Uses reportlab if available."""
    year = year or timezone.now().year
    requests_qs = LeaveRequest.objects.filter(
        employee=employee, start_date__year=year
    ).select_related('leave_type')

    buffer = io.BytesIO()
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet

        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = [Paragraph(f'Leave History - {employee.employee_code} ({year})', styles['Title'])]

        data = [['Leave Type', 'Start', 'End', 'Days', 'Status']]
        for lr in requests_qs:
            data.append([lr.leave_type.code, str(lr.start_date), str(lr.end_date), str(lr.total_days), lr.status])

        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C3E50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        doc.build(elements)
    except ImportError:
        # Fallback: plain text "PDF" if reportlab isn't installed.
        buffer.write(f'Leave History - {employee.employee_code} ({year})\n'.encode())
        for lr in requests_qs:
            buffer.write(
                f'{lr.leave_type.code} | {lr.start_date} - {lr.end_date} | '
                f'{lr.total_days} days | {lr.status}\n'.encode()
            )

    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="leave_history_{employee.employee_code}_{year}.pdf"'
    return response


def export_leave_approval_report_pdf(queryset, title='Leave Approval Report'):
    """PDF: Leave Approval Report (queryset of LeaveRequest, typically approved/rejected)."""
    buffer = io.BytesIO()
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet

        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = [Paragraph(title, styles['Title'])]

        data = [['Employee', 'Leave Type', 'Start', 'End', 'Status', 'Approved At']]
        for lr in queryset.select_related('employee', 'leave_type'):
            data.append([
                lr.employee.employee_code, lr.leave_type.code, str(lr.start_date),
                str(lr.end_date), lr.status, str(lr.approved_at or ''),
            ])
        table = Table(data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C3E50')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        doc.build(elements)
    except ImportError:
        buffer.write(f'{title}\n'.encode())
        for lr in queryset.select_related('employee', 'leave_type'):
            buffer.write(f'{lr.employee.employee_code} | {lr.leave_type.code} | {lr.status}\n'.encode())

    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="leave_approval_report.pdf"'
    return response


def export_annual_leave_register_excel(year=None):
    """Excel: Annual Leave Register - one row per employee/leave-type balance."""
    year = year or timezone.now().year
    balances = LeaveBalance.objects.filter(year=year).select_related('employee__user', 'leave_type')

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="annual_leave_register_{year}.xlsx"'

    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f'Leave Register {year}'
        ws.append(['Employee Code', 'Employee Name', 'Leave Type', 'Allocated', 'Used', 'Remaining'])
        for b in balances:
            ws.append([
                b.employee.employee_code,
                b.employee.user.get_full_name() or b.employee.user.username,
                b.leave_type.code,
                float(b.allocated_days),
                float(b.used_days),
                float(b.remaining_days),
            ])
        wb.save(response)
    except ImportError:
        # Fallback to CSV-like content if openpyxl isn't installed.
        response['Content-Type'] = 'text/csv'
        writer = csv.writer(response)
        writer.writerow(['Employee Code', 'Employee Name', 'Leave Type', 'Allocated', 'Used', 'Remaining'])
        for b in balances:
            writer.writerow([
                b.employee.employee_code,
                b.employee.user.get_full_name() or b.employee.user.username,
                b.leave_type.code, b.allocated_days, b.used_days, b.remaining_days,
            ])
    return response


def export_department_leave_summary_excel(year=None):
    """Excel: Department Leave Summary."""
    year = year or timezone.now().year
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="department_leave_summary_{year}.xlsx"'

    departments = Department.objects.all()
    rows = [department_leave_report(dept, year) for dept in departments]

    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f'Dept Summary {year}'
        ws.append(['Department', 'Allocated', 'Used', 'Utilization %', 'Pending', 'Approved', 'Rejected'])
        for r in rows:
            ws.append([
                r['department'], float(r['total_allocated_days']), float(r['total_used_days']),
                r['utilization_percent'], r['pending_requests'], r['approved_requests'], r['rejected_requests'],
            ])
        wb.save(response)
    except ImportError:
        response['Content-Type'] = 'text/csv'
        writer = csv.writer(response)
        writer.writerow(['Department', 'Allocated', 'Used', 'Utilization %', 'Pending', 'Approved', 'Rejected'])
        for r in rows:
            writer.writerow([
                r['department'], r['total_allocated_days'], r['total_used_days'],
                r['utilization_percent'], r['pending_requests'], r['approved_requests'], r['rejected_requests'],
            ])
    return response
