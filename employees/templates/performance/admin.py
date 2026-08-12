from django.contrib import admin

from .models import (
    AuditLog,
    Goal,
    HRReview,
    IncrementRecommendation,
    KeyResult,
    Objective,
    PerformanceCycle,
    PerformanceReview,
    PromotionRecommendation,
)


@admin.register(PerformanceCycle)
class PerformanceCycleAdmin(admin.ModelAdmin):
    list_display = ("cycle_name", "start_date", "end_date", "status")
    list_filter = ("status",)
    search_fields = ("cycle_name",)


class KeyResultInline(admin.TabularInline):
    model = KeyResult
    extra = 1


@admin.register(Objective)
class ObjectiveAdmin(admin.ModelAdmin):
    list_display = ("title", "employee", "performance_cycle", "progress_percentage")
    list_filter = ("performance_cycle",)
    search_fields = ("title", "employee__name")
    inlines = [KeyResultInline]


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = (
        "title", "employee", "performance_cycle", "goal_type", "weightage",
        "status", "self_rating", "manager_rating", "achievement_percentage",
    )
    list_filter = ("goal_type", "status", "performance_cycle")
    search_fields = ("title", "employee__name")
    autocomplete_fields = ("employee", "assigned_by", "objective")


@admin.register(PerformanceReview)
class PerformanceReviewAdmin(admin.ModelAdmin):
    list_display = (
        "employee", "performance_cycle", "status", "self_rating",
        "manager_rating", "final_rating", "promotion_recommended", "increment_percentage",
    )
    list_filter = ("status", "performance_cycle", "promotion_recommended")
    search_fields = ("employee__name",)
    readonly_fields = ("final_rating",)


@admin.register(HRReview)
class HRReviewAdmin(admin.ModelAdmin):
    list_display = ("performance_review", "decision", "reviewed_by", "reviewed_at")
    list_filter = ("decision",)


@admin.register(PromotionRecommendation)
class PromotionRecommendationAdmin(admin.ModelAdmin):
    list_display = (
        "performance_review", "current_designation", "recommended_designation",
        "status", "effective_date",
    )
    list_filter = ("status",)


@admin.register(IncrementRecommendation)
class IncrementRecommendationAdmin(admin.ModelAdmin):
    list_display = (
        "performance_review", "recommended_percentage", "approved_percentage",
        "status", "effective_date",
    )
    list_filter = ("status",)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "employee", "performance_cycle")
    list_filter = ("action",)
    search_fields = ("employee__name", "details")
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
