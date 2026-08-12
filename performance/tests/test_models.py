import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from performance.models import Goal, PerformanceCycle, PerformanceReview
from .factories import make_cycle, make_employee, make_goal


class PerformanceCycleModelTests(TestCase):
    def test_create_cycle(self):
        cycle = make_cycle()
        self.assertEqual(cycle.status, PerformanceCycle.Status.DRAFT)
        self.assertTrue(str(cycle))

    def test_start_after_end_raises(self):
        cycle = PerformanceCycle(
            cycle_name="Bad Cycle",
            start_date=datetime.date(2026, 6, 1),
            end_date=datetime.date(2026, 1, 1),
        )
        with self.assertRaises(ValidationError):
            cycle.full_clean()

    def test_is_active_property(self):
        cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        self.assertTrue(cycle.is_active)


class GoalModelTests(TestCase):
    def setUp(self):
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)

    def test_achievement_percentage_capped_at_100(self):
        goal = make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            target_value=Decimal("100"), achieved_value=Decimal("150"),
        )
        self.assertEqual(goal.achievement_percentage, Decimal("100.00"))

    def test_achievement_percentage_no_target(self):
        goal = make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            target_value=None, achieved_value=Decimal("10"),
        )
        self.assertEqual(goal.achievement_percentage, Decimal("0.00"))

    def test_achievement_percentage_normal(self):
        goal = make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            target_value=Decimal("200"), achieved_value=Decimal("100"),
        )
        self.assertEqual(goal.achievement_percentage, Decimal("50.00"))


class PerformanceReviewModelTests(TestCase):
    def test_unique_employee_per_cycle(self):
        employee = make_employee()
        cycle = make_cycle()
        PerformanceReview.objects.create(employee=employee, performance_cycle=cycle)
        with self.assertRaises(Exception):
            PerformanceReview.objects.create(employee=employee, performance_cycle=cycle)

    def test_mark_reviewed_now_sets_date(self):
        review = PerformanceReview.objects.create(
            employee=make_employee(), performance_cycle=make_cycle()
        )
        self.assertIsNone(review.review_date)
        review.mark_reviewed_now()
        self.assertIsNotNone(review.review_date)
