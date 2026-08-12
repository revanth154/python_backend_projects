from rest_framework import serializers

from .models import Goal, PerformanceCycle, PerformanceReview
from .services import calculate_goal_achievement_score, determine_performance_grade


class PerformanceCycleSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerformanceCycle
        fields = [
            "id", "cycle_name", "start_date", "end_date", "status",
            "description", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class GoalSerializer(serializers.ModelSerializer):
    achievement_percentage = serializers.DecimalField(
        max_digits=5, decimal_places=2, read_only=True
    )

    class Meta:
        model = Goal
        fields = [
            "id", "employee", "performance_cycle", "title", "description",
            "goal_type", "weightage", "target_value", "achieved_value",
            "status", "achievement_percentage", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "achievement_percentage"]


class PerformanceReviewSerializer(serializers.ModelSerializer):
    grade = serializers.SerializerMethodField()
    goal_achievement_score = serializers.SerializerMethodField()

    class Meta:
        model = PerformanceReview
        fields = [
            "id", "employee", "performance_cycle", "self_rating", "manager_rating",
            "final_rating", "self_comments", "manager_comments", "hr_comments",
            "promotion_recommended", "increment_percentage", "status",
            "review_date", "grade", "goal_achievement_score",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "final_rating", "promotion_recommended", "increment_percentage",
            "status", "review_date", "created_at", "updated_at",
        ]

    def get_grade(self, obj):
        return determine_performance_grade(obj.final_rating)

    def get_goal_achievement_score(self, obj):
        return calculate_goal_achievement_score(obj.employee, obj.performance_cycle)


class SelfReviewSubmitSerializer(serializers.Serializer):
    performance_cycle = serializers.PrimaryKeyRelatedField(
        queryset=PerformanceCycle.objects.all()
    )
    self_rating = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=5)
    self_comments = serializers.CharField(allow_blank=True, required=False, default="")


class ManagerReviewSerializer(serializers.Serializer):
    manager_rating = serializers.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=5)
    manager_comments = serializers.CharField(allow_blank=True, required=False, default="")


class HRReviewSerializer(serializers.Serializer):
    hr_comments = serializers.CharField(allow_blank=True, required=False, default="")
    increment_percentage = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=30, required=False, allow_null=True
    )
    promotion_recommended = serializers.BooleanField(required=False, allow_null=True, default=None)
    finalize = serializers.BooleanField(required=False, default=True)
