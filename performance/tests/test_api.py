from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from employees.models import Employee
from performance.models import Goal, PerformanceCycle, PerformanceReview
from .factories import make_cycle, make_employee, make_goal

User = get_user_model()


class PerformanceCycleAPITests(APITestCase):
    def setUp(self):
        self.hr_employee = make_employee(role=Employee.Role.HR)
        self.client.force_authenticate(user=self.hr_employee.user)

    def test_hr_can_create_cycle(self):
        payload = {
            "cycle_name": "FY26 Annual",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
        }
        response = self.client.post("/api/v1/performance/cycles/", payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PerformanceCycle.objects.count(), 1)

    def test_non_hr_cannot_create_cycle(self):
        employee = make_employee(role=Employee.Role.EMPLOYEE)
        self.client.force_authenticate(user=employee.user)
        response = self.client.post(
            "/api/v1/performance/cycles/",
            {"cycle_name": "X", "start_date": "2026-01-01", "end_date": "2026-12-31"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_cycles(self):
        make_cycle()
        response = self.client.get("/api/v1/performance/cycles/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class GoalAPITests(APITestCase):
    def setUp(self):
        self.hr_employee = make_employee(role=Employee.Role.HR)
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)

    def test_hr_can_create_goal(self):
        self.client.force_authenticate(user=self.hr_employee.user)
        payload = {
            "employee": self.employee.id,
            "performance_cycle": self.cycle.id,
            "title": "Improve test coverage",
            "goal_type": Goal.GoalType.KPI,
            "weightage": "50.00",
        }
        response = self.client.post("/api/v1/performance/goals/", payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_goal_weightage_over_100_rejected(self):
        self.client.force_authenticate(user=self.hr_employee.user)
        make_goal(employee=self.employee, performance_cycle=self.cycle, weightage=Decimal("70"))
        payload = {
            "employee": self.employee.id,
            "performance_cycle": self.cycle.id,
            "title": "Second goal",
            "goal_type": Goal.GoalType.KPI,
            "weightage": "50.00",
        }
        response = self.client.post("/api/v1/performance/goals/", payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_employee_sees_own_goals_only(self):
        other_employee = make_employee()
        make_goal(employee=self.employee, performance_cycle=self.cycle)
        make_goal(employee=other_employee, performance_cycle=self.cycle)
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.get("/api/v1/performance/goals/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {g["employee"] for g in response.data.get("results", response.data)}
        self.assertEqual(returned_ids, {self.employee.id})


class ReviewAPITests(APITestCase):
    def setUp(self):
        self.manager = make_employee(role=Employee.Role.MANAGER)
        self.employee = make_employee(manager=self.manager)
        self.hr_employee = make_employee(role=Employee.Role.HR)
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            weightage=Decimal("100"), target_value=Decimal("10"), achieved_value=Decimal("10"),
        )

    def test_self_review_submission(self):
        self.client.force_authenticate(user=self.employee.user)
        response = self.client.post(
            "/api/v1/performance/reviews/self/",
            {"performance_cycle": self.cycle.id, "self_rating": "4.00"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], PerformanceReview.Status.SELF_SUBMITTED)

    def test_manager_review_updates_status(self):
        review = PerformanceReview.objects.create(
            employee=self.employee, performance_cycle=self.cycle,
            self_rating=Decimal("4.0"), status=PerformanceReview.Status.SELF_SUBMITTED,
        )
        self.client.force_authenticate(user=self.manager.user)
        response = self.client.put(
            f"/api/v1/performance/reviews/{review.id}/manager/",
            {"manager_rating": "4.5"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], PerformanceReview.Status.MANAGER_REVIEWED)

    def test_non_manager_cannot_submit_manager_review(self):
        other_manager = make_employee(role=Employee.Role.MANAGER)
        review = PerformanceReview.objects.create(
            employee=self.employee, performance_cycle=self.cycle,
            self_rating=Decimal("4.0"), status=PerformanceReview.Status.SELF_SUBMITTED,
        )
        self.client.force_authenticate(user=other_manager.user)
        response = self.client.put(
            f"/api/v1/performance/reviews/{review.id}/manager/",
            {"manager_rating": "4.5"},
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_review_finalizes(self):
        review = PerformanceReview.objects.create(
            employee=self.employee, performance_cycle=self.cycle,
            self_rating=Decimal("4.0"), manager_rating=Decimal("4.5"),
            status=PerformanceReview.Status.MANAGER_REVIEWED,
        )
        self.client.force_authenticate(user=self.hr_employee.user)
        response = self.client.put(
            f"/api/v1/performance/reviews/{review.id}/hr/",
            {"hr_comments": "Great work"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], PerformanceReview.Status.COMPLETED)
        self.assertIsNotNone(response.data["final_rating"])
