"""
performance/services.py

All business logic for the Performance module lives here. Views should
only validate requests and delegate to these functions - no business
logic should live in views.py.
"""
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Goal, PerformanceCycle, PerformanceReview
from .notifications import (
    notify_final_rating_published,
    notify_goal_assigned,
    notify_hr_approval,
    notify_manager_review_completed,
    notify_self_review_submitted,
)
from .validators import (
    validate_cycle_is_active,
    validate_full_weightage_reached,
    validate_goal_weightage_total,
    validate_increment_percentage,
    validate_promotion_eligibility,
    validate_review_editable,
)

# Rating weights per Module 6
SELF_WEIGHT = Decimal("0.20")
MANAGER_WEIGHT = Decimal("0.60")
GOAL_ACHIEVEMENT_WEIGHT = Decimal("0.20")

GRADE_BANDS = (
    (Decimal("4.5"), "A - Outstanding"),
    (Decimal("4.0"), "B - Exceeds Expectations"),
    (Decimal("3.0"), "C - Meets Expectations"),
    (Decimal("2.0"), "D - Needs Improvement"),
    (Decimal("0.0"), "E - Unsatisfactory"),
)


def _round2(value: Decimal) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# Cycle
# ---------------------------------------------------------------------------
def create_cycle(*, cycle_name, start_date, end_date, description="", status=None):
    cycle = PerformanceCycle(
        cycle_name=cycle_name,
        start_date=start_date,
        end_date=end_date,
        description=description,
        status=status or PerformanceCycle.Status.DRAFT,
    )
    cycle.full_clean()
    cycle.save()
    return cycle


# ---------------------------------------------------------------------------
# Goals
# ---------------------------------------------------------------------------
@transaction.atomic
def assign_goal(*, employee, performance_cycle, title, goal_type, weightage,
                 description="", target_value=None, status=None):
    validate_goal_weightage_total(
        employee_id=employee.id, performance_cycle_id=performance_cycle.id
    )
    remaining = Decimal("100") - validate_goal_weightage_total(
        employee_id=employee.id, performance_cycle_id=performance_cycle.id
    )
    if Decimal(weightage) > remaining:
        raise ValidationError(
            f"Weightage {weightage}% exceeds remaining allowance of {remaining}%."
        )

    goal = Goal(
        employee=employee,
        performance_cycle=performance_cycle,
        title=title,
        description=description,
        goal_type=goal_type,
        weightage=weightage,
        target_value=target_value,
        status=status or Goal.Status.NOT_STARTED,
    )
    goal.full_clean()
    goal.save()
    notify_goal_assigned(goal)
    return goal


def calculate_goal_achievement_score(employee, performance_cycle) -> Decimal:
    """
    Weighted average achievement (0-100 scale) across all goals for the
    employee in the given cycle, weighted by each goal's `weightage`.
    """
    goals = Goal.objects.filter(employee=employee, performance_cycle=performance_cycle)
    if not goals.exists():
        return Decimal("0.00")

    total_weight = sum((g.weightage for g in goals), Decimal("0"))
    if total_weight == 0:
        return Decimal("0.00")

    weighted_sum = sum(
        (g.achievement_percentage * g.weightage for g in goals), Decimal("0")
    )
    return _round2(weighted_sum / total_weight)


# ---------------------------------------------------------------------------
# Reviews - workflow: self -> manager -> hr -> final
# ---------------------------------------------------------------------------
@transaction.atomic
def submit_self_review(*, employee, performance_cycle, self_rating, self_comments=""):
    validate_cycle_is_active(performance_cycle)

    review, _ = PerformanceReview.objects.get_or_create(
        employee=employee, performance_cycle=performance_cycle
    )
    validate_review_editable(review)

    review.self_rating = self_rating
    review.self_comments = self_comments
    review.status = PerformanceReview.Status.SELF_SUBMITTED
    review.full_clean()
    review.save()
    notify_self_review_submitted(review)
    return review


@transaction.atomic
def manager_review(*, review: PerformanceReview, manager, manager_rating, manager_comments=""):
    validate_cycle_is_active(review.performance_cycle)
    validate_review_editable(review)

    if review.status not in (
        PerformanceReview.Status.SELF_SUBMITTED,
        PerformanceReview.Status.MANAGER_REVIEWED,
    ):
        raise ValidationError(
            "Manager review requires the employee to have submitted a self review first."
        )

    review.manager_rating = manager_rating
    review.manager_comments = manager_comments
    review.status = PerformanceReview.Status.MANAGER_REVIEWED
    review.full_clean()
    review.save()
    notify_manager_review_completed(review)
    return review


@transaction.atomic
def hr_review(*, review: PerformanceReview, hr_comments="", increment_percentage=None,
              promotion_recommended=None, finalize=True):
    """
    HR performs final approval: computes final rating, applies increment /
    promotion recommendation, and (optionally) marks the review COMPLETED.
    """
    validate_review_editable(review)

    if review.status != PerformanceReview.Status.MANAGER_REVIEWED:
        raise ValidationError("Review must be manager-reviewed before HR approval.")

    if increment_percentage is not None:
        validate_increment_percentage(increment_percentage)

    final_rating = calculate_final_rating(review)
    review.final_rating = final_rating
    review.hr_comments = hr_comments
    review.increment_percentage = (
        increment_percentage
        if increment_percentage is not None
        else recommend_increment(final_rating)
    )
    review.promotion_recommended = (
        promotion_recommended
        if promotion_recommended is not None
        else recommend_promotion(final_rating)
    )
    review.status = (
        PerformanceReview.Status.COMPLETED
        if finalize
        else PerformanceReview.Status.HR_APPROVED
    )
    review.mark_reviewed_now()
    review.full_clean()
    review.save()

    notify_hr_approval(review)
    if finalize:
        notify_final_rating_published(review)
    return review


# ---------------------------------------------------------------------------
# Rating calculation (Module 6)
# ---------------------------------------------------------------------------
def calculate_final_rating(review: PerformanceReview) -> Decimal:
    """
    Final Rating = (Self Rating x 20%) + (Manager Rating x 60%)
                   + (Goal Achievement x 20%)

    Goal Achievement is normalized from a 0-100 scale to a 0-5 scale before
    weighting, so the final rating stays on the same 0-5 scale as the
    self/manager ratings.
    """
    self_rating = review.self_rating or Decimal("0")
    manager_rating = review.manager_rating or Decimal("0")
    goal_achievement_pct = calculate_goal_achievement_score(
        review.employee, review.performance_cycle
    )
    goal_achievement_on_5 = (goal_achievement_pct / Decimal("100")) * Decimal("5")

    final = (
        (Decimal(self_rating) * SELF_WEIGHT)
        + (Decimal(manager_rating) * MANAGER_WEIGHT)
        + (goal_achievement_on_5 * GOAL_ACHIEVEMENT_WEIGHT)
    )
    return _round2(final)


def determine_performance_grade(final_rating) -> str:
    if final_rating is None:
        return "N/A"
    rating = Decimal(final_rating)
    for threshold, grade in GRADE_BANDS:
        if rating >= threshold:
            return grade
    return GRADE_BANDS[-1][1]


def recommend_increment(final_rating) -> Decimal:
    """
    Maps final rating (0-5) to an increment percentage within the
    mandated 0-30% range.
    """
    if final_rating is None:
        return Decimal("0.00")
    rating = Decimal(final_rating)
    if rating >= Decimal("4.5"):
        pct = Decimal("30.00")
    elif rating >= Decimal("4.0"):
        pct = Decimal("20.00")
    elif rating >= Decimal("3.0"):
        pct = Decimal("10.00")
    elif rating >= Decimal("2.0"):
        pct = Decimal("5.00")
    else:
        pct = Decimal("0.00")
    validate_increment_percentage(pct)
    return pct


def recommend_promotion(final_rating) -> bool:
    """Rule: Promotion recommendation requires final rating >= 4.5/5."""
    return validate_promotion_eligibility(final_rating)
