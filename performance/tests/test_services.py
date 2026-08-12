from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from performance import services
from performance.models import Goal, PerformanceCycle, PerformanceReview
from .factories import make_cycle, make_employee, make_goal, make_review


class RatingCalculationTests(TestCase):
    def setUp(self):
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            weightage=Decimal("100"), target_value=Decimal("100"),
            achieved_value=Decimal("100"),
        )
        self.review = make_review(
            employee=self.employee, performance_cycle=self.cycle,
            self_rating=Decimal("4.00"), manager_rating=Decimal("5.00"),
        )

    def test_final_rating_formula(self):
        # self 4*0.2=0.8, manager 5*0.6=3.0, goal 100% -> 5*0.2=1.0 => 4.80
        rating = services.calculate_final_rating(self.review)
        self.assertEqual(rating, Decimal("4.80"))

    def test_goal_achievement_score_weighted_average(self):
        score = services.calculate_goal_achievement_score(self.employee, self.cycle)
        self.assertEqual(score, Decimal("100.00"))

    def test_goal_achievement_no_goals(self):
        cycle2 = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        score = services.calculate_goal_achievement_score(self.employee, cycle2)
        self.assertEqual(score, Decimal("0.00"))


class PromotionLogicTests(TestCase):
    def test_promotion_recommended_at_threshold(self):
        self.assertTrue(services.recommend_promotion(Decimal("4.5")))

    def test_promotion_not_recommended_below_threshold(self):
        self.assertFalse(services.recommend_promotion(Decimal("4.49")))

    def test_promotion_none_rating(self):
        self.assertFalse(services.recommend_promotion(None))


class IncrementCalculationTests(TestCase):
    def test_increment_top_band(self):
        self.assertEqual(services.recommend_increment(Decimal("4.5")), Decimal("30.00"))

    def test_increment_mid_band(self):
        self.assertEqual(services.recommend_increment(Decimal("3.5")), Decimal("10.00"))

    def test_increment_bottom_band(self):
        self.assertEqual(services.recommend_increment(Decimal("1.0")), Decimal("0.00"))

    def test_increment_within_bounds(self):
        for rating in [Decimal("0"), Decimal("2.5"), Decimal("5.0")]:
            pct = services.recommend_increment(rating)
            self.assertGreaterEqual(pct, Decimal("0"))
            self.assertLessEqual(pct, Decimal("30"))


class GradeTests(TestCase):
    def test_grades(self):
        self.assertEqual(services.determine_performance_grade(Decimal("4.7"))[0], "A")
        self.assertEqual(services.determine_performance_grade(Decimal("4.1"))[0], "B")
        self.assertEqual(services.determine_performance_grade(Decimal("3.2"))[0], "C")
        self.assertEqual(services.determine_performance_grade(Decimal("2.1"))[0], "D")
        self.assertEqual(services.determine_performance_grade(Decimal("1.0"))[0], "E")
        self.assertEqual(services.determine_performance_grade(None), "N/A")


class WorkflowTests(TestCase):
    def setUp(self):
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)
        make_goal(
            employee=self.employee, performance_cycle=self.cycle,
            weightage=Decimal("100"), target_value=Decimal("10"),
            achieved_value=Decimal("8"),
        )

    def test_full_workflow(self):
        review = services.submit_self_review(
            employee=self.employee, performance_cycle=self.cycle,
            self_rating=Decimal("4.0"), self_comments="Did well",
        )
        self.assertEqual(review.status, PerformanceReview.Status.SELF_SUBMITTED)

        review = services.manager_review(
            review=review, manager=None, manager_rating=Decimal("4.5"),
            manager_comments="Agreed",
        )
        self.assertEqual(review.status, PerformanceReview.Status.MANAGER_REVIEWED)

        review = services.hr_review(review=review, hr_comments="Approved")
        self.assertEqual(review.status, PerformanceReview.Status.COMPLETED)
        self.assertIsNotNone(review.final_rating)
        self.assertIsNotNone(review.increment_percentage)

    def test_reviews_blocked_on_inactive_cycle(self):
        self.cycle.status = PerformanceCycle.Status.DRAFT
        self.cycle.save()
        with self.assertRaises(ValidationError):
            services.submit_self_review(
                employee=self.employee, performance_cycle=self.cycle,
                self_rating=Decimal("4.0"),
            )

    def test_final_rating_immutable_after_completion(self):
        review = services.submit_self_review(
            employee=self.employee, performance_cycle=self.cycle, self_rating=Decimal("4.0")
        )
        review = services.manager_review(
            review=review, manager=None, manager_rating=Decimal("4.0")
        )
        review = services.hr_review(review=review)
        with self.assertRaises(ValidationError):
            services.manager_review(review=review, manager=None, manager_rating=Decimal("2.0"))

    def test_manager_review_requires_self_review_first(self):
        review = PerformanceReview.objects.create(
            employee=self.employee, performance_cycle=self.cycle
        )
        with self.assertRaises(ValidationError):
            services.manager_review(review=review, manager=None, manager_rating=Decimal("4.0"))


class GoalWeightageTests(TestCase):
    def setUp(self):
        self.employee = make_employee()
        self.cycle = make_cycle(status=PerformanceCycle.Status.ACTIVE)

    def test_assign_goal_within_limit(self):
        goal = services.assign_goal(
            employee=self.employee, performance_cycle=self.cycle,
            title="Goal A", goal_type=Goal.GoalType.KPI, weightage=Decimal("60"),
        )
        self.assertEqual(goal.weightage, Decimal("60"))

    def test_assign_goal_exceeding_remaining_raises(self):
        services.assign_goal(
            employee=self.employee, performance_cycle=self.cycle,
            title="Goal A", goal_type=Goal.GoalType.KPI, weightage=Decimal("60"),
        )
        with self.assertRaises(ValidationError):
            services.assign_goal(
                employee=self.employee, performance_cycle=self.cycle,
                title="Goal B", goal_type=Goal.GoalType.KPI, weightage=Decimal("50"),
            )
