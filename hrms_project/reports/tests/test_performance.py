"""
Module 11: Performance testing - measures response time and DB query
count for the Employee List, Dashboard, and Search APIs.

These are lightweight, CI-friendly performance checks (not full load
tests): they assert an upper bound on query count to catch N+1
regressions, and print timing for visibility in the test report.
"""
import time

from django.test.utils import CaptureQueriesContext
from django.db import connection
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from employees.tests.factories import make_department, make_employee, make_user

PERFORMANCE_LOG = []


class PerformanceTestCase(APITestCase):
    def setUp(self):
        self.admin = make_user(role="ADMIN", username="perf_admin")
        access = AccessToken.for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        dept = make_department(name="PerfDept", code="PRF")
        for i in range(30):
            make_employee(department=dept, employee_id=f"PERFEMP{i:03d}")

    def _measure(self, label, url):
        with CaptureQueriesContext(connection) as ctx:
            start = time.perf_counter()
            response = self.client.get(url)
            elapsed_ms = (time.perf_counter() - start) * 1000
        PERFORMANCE_LOG.append({
            "endpoint": label,
            "response_time_ms": round(elapsed_ms, 2),
            "query_count": len(ctx.captured_queries),
            "status_code": response.status_code,
        })
        return response, elapsed_ms, len(ctx.captured_queries)

    def test_employee_list_api_performance(self):
        response, elapsed_ms, query_count = self._measure("employee_list", "/api/v1/employees/")
        self.assertEqual(response.status_code, 200)
        # Should not N+1 per employee (select_related is used in the view).
        self.assertLess(query_count, 10)
        self.assertLess(elapsed_ms, 1000)

    def test_dashboard_api_performance(self):
        response, elapsed_ms, query_count = self._measure("dashboard", "/api/v1/reports/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertLess(query_count, 10)
        self.assertLess(elapsed_ms, 1000)

    def test_search_api_performance(self):
        response, elapsed_ms, query_count = self._measure("search", "/api/v1/employees/?search=PERFEMP")
        self.assertEqual(response.status_code, 200)
        self.assertLess(query_count, 10)
        self.assertLess(elapsed_ms, 1000)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        if PERFORMANCE_LOG:
            print("\n--- Performance Results (Module 11) ---")
            for entry in PERFORMANCE_LOG:
                print(
                    f"  {entry['endpoint']:15s} | "
                    f"{entry['response_time_ms']:8.2f} ms | "
                    f"{entry['query_count']:2d} queries | "
                    f"status {entry['status_code']}"
                )
