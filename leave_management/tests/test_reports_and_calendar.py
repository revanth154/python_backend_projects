from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from leave_management import reports as reports_module
from leave_management.models import LeaveRequest
from leave_management.services import LeaveService
from leave_management.utils import current_year, get_or_none, date_range
from .factories import make_department, make_employee, make_leave_type, future_weekday


class CalendarAndDashboardAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.manager = make_employee('mgrcal', role='MANAGER', department=self.dept)
        self.employee = make_employee('empcal', department=self.dept, manager=self.manager)
        self.leave_type = make_leave_type(code='CL', quota=12)

        self.leave_request = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(3), end_date=future_weekday(3) + timedelta(days=1),
        )
        LeaveService.approve_leave(self.leave_request, approver=self.manager, level='MANAGER')

    def test_monthly_calendar_requires_auth(self):
        response = self.client.get('/api/v1/leaves/calendar/monthly/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_monthly_calendar_returns_data(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/calendar/monthly/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('leaves', response.data)

    def test_team_calendar_manager_only(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/calendar/team/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.manager.user)
        response = self.client.get('/api/v1/leaves/calendar/team/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_upcoming_leaves(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/calendar/upcoming/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employees_on_leave_today(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/calendar/on-leave-today/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_dashboard_returns_counts(self):
        self.client.force_authenticate(user=self.manager.user)
        response = self.client.get('/api/v1/leaves/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('employees_on_leave_today', response.data)
        self.assertIn('upcoming_leave_requests', response.data)
        self.assertIn('pending_approvals', response.data)

    def test_dashboard_for_hr_and_employee_roles(self):
        hr = make_employee('hrcal', role='HR', department=self.dept)
        self.client.force_authenticate(user=hr.user)
        response = self.client.get('/api/v1/leaves/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get('/api/v1/leaves/dashboard/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ExportAPITests(APITestCase):
    def setUp(self):
        self.dept = make_department()
        self.hr = make_employee('hrexport', role='HR', department=self.dept)
        self.employee = make_employee('empexport', department=self.dept)
        self.leave_type = make_leave_type(code='CL', quota=12)
        self.leave_request = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(4), end_date=future_weekday(4) + timedelta(days=1),
        )

    def test_export_transactions_csv(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get('/api/v1/leaves/export/transactions.csv')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'text/csv')

    def test_export_employee_history_pdf_self_allowed(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get(f'/api/v1/leaves/export/history/{self.employee.employee_code}.pdf')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_export_employee_history_pdf_blocked_for_others(self):
        other = make_employee('otherexport', department=self.dept)
        self.client.force_authenticate(user=other.user)
        response = self.client.get(f'/api/v1/leaves/export/history/{self.employee.employee_code}.pdf')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_export_approval_report_pdf_hr_only(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get('/api/v1/leaves/export/approval-report.pdf')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_export_annual_register_excel(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get('/api/v1/leaves/export/annual-register.xlsx')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_export_department_summary_excel(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get('/api/v1/leaves/export/department-summary.xlsx')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class ReportsModuleTests(TestCase):
    """Module 8: Reports & Analytics - direct function-level tests."""

    def setUp(self):
        self.dept = make_department()
        self.manager = make_employee('mgrrep', role='MANAGER', department=self.dept)
        self.employee = make_employee('emprep', department=self.dept, manager=self.manager)
        self.leave_type = make_leave_type(code='EL', quota=15)
        self.year = future_weekday(3).year

        lr = LeaveService.apply_leave(
            employee=self.employee, leave_type=self.leave_type,
            start_date=future_weekday(3), end_date=future_weekday(3) + timedelta(days=1),
        )
        LeaveService.approve_leave(lr, approver=self.manager, level='MANAGER')
        LeaveService.approve_leave(lr, approver=self.manager, level='HR')

    def test_employee_leave_summary_report(self):
        summary = reports_module.employee_leave_summary_report(self.employee, year=self.year)
        self.assertEqual(len(summary), 1)
        self.assertEqual(summary[0]['leave_type'], 'EL')

    def test_department_leave_report(self):
        report = reports_module.department_leave_report(self.dept, year=self.year)
        self.assertEqual(report['department'], self.dept.name)
        self.assertGreaterEqual(report['total_used_days'], Decimal('0'))

    def test_most_used_leave_type(self):
        result = reports_module.most_used_leave_type(year=self.year)
        self.assertTrue(any(r['leave_type__code'] == 'EL' for r in result))

    def test_monthly_leave_trends(self):
        trends = reports_module.monthly_leave_trends(year=self.year)
        self.assertTrue(len(trends) >= 1)

    def test_average_leave_per_employee(self):
        avg = reports_module.average_leave_per_employee(year=self.year)
        self.assertGreaterEqual(avg, 0)

    def test_employees_with_zero_balance(self):
        small_type = make_leave_type(name='WFH', code='WFH', quota=0)
        LeaveService.get_or_create_balance(self.employee, small_type, self.year)
        zero_balance_employees = reports_module.employees_with_zero_balance(year=self.year)
        self.assertIn(self.employee, zero_balance_employees)

    def test_company_analytics_aggregates_everything(self):
        analytics = reports_module.company_analytics(year=self.year)
        self.assertIn('most_used_leave_type', analytics)
        self.assertIn('monthly_trends', analytics)
        self.assertIn('average_leave_per_employee', analytics)
        self.assertIn('employees_with_zero_balance', analytics)

    def test_export_transactions_csv_function(self):
        response = reports_module.export_leave_transactions_csv(LeaveRequest.objects.all())
        self.assertEqual(response['Content-Type'], 'text/csv')

    def test_export_employee_history_pdf_function(self):
        response = reports_module.export_employee_leave_history_pdf(self.employee, year=self.year)
        self.assertEqual(response['Content-Type'], 'application/pdf')


class UtilsTests(TestCase):
    def test_current_year_returns_int(self):
        self.assertEqual(current_year(), date.today().year)

    def test_get_or_none_returns_none_for_missing(self):
        from accounts.models import Employee
        self.assertIsNone(get_or_none(Employee, employee_code='DOES-NOT-EXIST'))

    def test_get_or_none_returns_instance(self):
        dept = make_department()
        self.assertEqual(get_or_none(type(dept), code=dept.code), dept)

    def test_date_range_yields_inclusive_dates(self):
        days = list(date_range(date(2026, 1, 1), date(2026, 1, 3)))
        self.assertEqual(days, [date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3)])
