from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from django.test import TestCase

from employees.models import Employee
from performance import reports
from performance.models import PerformanceCycle, PerformanceReview
from .factories import make_cycle, make_employee, make_goal, make_review


class ReportBuilderTests(TestCase):
    def setUp(self):
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            weightage=Decimal("100"), target_value=Decimal("10"), achieved_value=Decimal("10"),
        )
        make_review(
            employee=self.employee, performance_cycle=self.cycle,
            self_rating=Decimal("4"), manager_rating=Decimal("5"),
            final_rating=Decimal("4.8"), promotion_recommended=True,
            increment_percentage=Decimal("30"),
        )

    def test_employee_report_contains_goals_and_rating(self):
        data = reports.build_employee_performance_report(self.employee, self.cycle)
        self.assertEqual(len(data["goals"]), 1)
        self.assertEqual(data["final_rating"], 4.8)
        self.assertTrue(data["promotion_recommended"])

    def test_department_report_averages(self):
        data = reports.build_department_performance_report(
            self.employee.department, self.cycle
        )
        self.assertEqual(data["average_rating"], 4.8)
        self.assertEqual(len(data["top_performers"]), 1)

    def test_company_analytics_distribution(self):
        data = reports.build_company_analytics(self.cycle)
        self.assertEqual(data["promotion_recommendations"], 1)
        self.assertIn("A - Outstanding", data["rating_distribution"])

    def test_csv_export(self):
        csv_text = reports.export_as_csv(
            [{"title": "Goal 1", "weightage": 100}], fieldnames=["title", "weightage"]
        )
        self.assertIn("Goal 1", csv_text)

    def test_excel_export(self):
        xlsx_bytes = reports.export_as_excel(
            [{"title": "Goal 1", "weightage": 100}], fieldnames=["title", "weightage"]
        )
        self.assertTrue(len(xlsx_bytes) > 0)

    def test_pdf_export(self):
        pdf_bytes = reports.export_as_pdf(
            "Report", [{"title": "Goal 1", "weightage": 100}], fieldnames=["title", "weightage"]
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))


class DashboardAPITests(APITestCase):
    def setUp(self):
        self.hr = make_employee(role=Employee.Role.HR)
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        make_review(
            employee=self.employee, performance_cycle=self.cycle,
            final_rating=Decimal("4.8"), promotion_recommended=True,
            status=PerformanceReview.Status.COMPLETED,
        )

    def test_hr_dashboard(self):
        self.client.force_authenticate(user=self.hr.user)
        response = self.client.get("/api/v1/performance/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["promotion_candidates"]), 1)

    def test_employee_dashboard_scoped(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get("/api/v1/performance/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class AnalyticsAPITests(APITestCase):
    def setUp(self):
        self.hr = make_employee(role=Employee.Role.HR)
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            weightage=Decimal("100"), target_value=Decimal("10"), achieved_value=Decimal("10"),
        )
        make_review(
            employee=self.employee, performance_cycle=self.cycle,
            final_rating=Decimal("4.8"),
        )
        self.client.force_authenticate(user=self.hr.user)

    def test_employee_report_endpoint_json(self):
        response = self.client.get(
            f"/api/v1/performance/reports/employee/{self.employee.id}/{self.cycle.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_report_endpoint_csv(self):
        response = self.client.get(
            f"/api/v1/performance/reports/employee/{self.employee.id}/{self.cycle.id}/?export_format=csv"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "text/csv")

    def test_department_report_endpoint(self):
        response = self.client.get(
            f"/api/v1/performance/reports/department/{self.employee.department.id}/{self.cycle.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_company_analytics_endpoint(self):
        response = self.client.get(
            f"/api/v1/performance/reports/company/{self.cycle.id}/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
