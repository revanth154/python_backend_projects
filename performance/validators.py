"""
performance/validators.py

Standalone validation functions enforcing the module's business rules.
Kept separate from services.py so they can be unit-tested in isolation
and reused by serializers.
"""
from decimal import Decimal

from django.core.exceptions import ValidationError

from .models import Goal, PerformanceCycle

PROMOTION_MIN_RATING = Decimal("4.5")
INCREMENT_MIN = Decimal("0")
INCREMENT_MAX = Decimal("30")


def validate_cycle_is_active(performance_cycle: PerformanceCycle):
    """Rule: Only active performance cycles accept reviews."""
    if performance_cycle.status != PerformanceCycle.Status.ACTIVE:
        raise ValidationError(
            "Reviews can only be submitted for an active performance cycle."
        )


def validate_goal_weightage_total(employee_id, performance_cycle_id, exclude_goal_id=None):
    """Rule: Goal weightage must total 100% per employee (per cycle)."""
    qs = Goal.objects.filter(
        employee_id=employee_id, performance_cycle_id=performance_cycle_id
    )
    if exclude_goal_id:
        qs = qs.exclude(id=exclude_goal_id)
    total = sum((g.weightage for g in qs), Decimal("0"))
    if total > Decimal("100"):
        raise ValidationError(
            f"Total goal weightage ({total}%) exceeds 100% for this employee/cycle."
        )
    return total


def validate_full_weightage_reached(employee_id, performance_cycle_id):
    """Used before finalizing a review: weightage must equal exactly 100%."""
    total = validate_goal_weightage_total(employee_id, performance_cycle_id)
    if total != Decimal("100"):
        raise ValidationError(
            f"Goal weightage must total exactly 100% before final rating "
            f"(currently {total}%)."
        )


def validate_increment_percentage(value):
    """Rule: Increment percentage must be between 0-30%."""
    if value is None:
        return
    if not (INCREMENT_MIN <= Decimal(value) <= INCREMENT_MAX):
        raise ValidationError("Increment percentage must be between 0 and 30.")


def validate_promotion_eligibility(final_rating):
    """Rule: Promotion recommendation requires a minimum final rating of 4.5/5."""
    if final_rating is None:
        return False
    return Decimal(final_rating) >= PROMOTION_MIN_RATING


def validate_review_editable(review):
    """Rule: Final rating cannot be modified after completion."""
    if review.status == review.Status.COMPLETED:
        raise ValidationError("This review is completed and can no longer be modified.")
