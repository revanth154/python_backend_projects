from django.contrib import admin

from .models import AuditLog, Goal, PerformanceCycle, PerformanceReview


@admin.register(PerformanceCycle)
class PerformanceCycleAdmin(admin.ModelAdmin):
    list_display = ("cycle_name", "status", "start_date", "end_date")
    list_filter = ("status",)
    search_fields = ("cycle_name",)


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ("title", "employee", "performance_cycle", "goal_type", "weightage", "status")
    list_filter = ("goal_type", "status", "performance_cycle")
    search_fields = ("title",)


@admin.register(PerformanceReview)
class PerformanceReviewAdmin(admin.ModelAdmin):
    list_display = (
        "employee", "performance_cycle", "self_rating", "manager_rating",
        "final_rating", "status", "promotion_recommended", "increment_percentage",
    )
    list_filter = ("status", "performance_cycle", "promotion_recommended")
    readonly_fields = ("final_rating", "review_date")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "employee", "performance_cycle", "created_at")
    list_filter = ("action", "performance_cycle")
    readonly_fields = ("action", "employee", "performance_cycle", "details", "created_at")
