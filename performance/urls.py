from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.dashboard, name="dashboard"),

    path("goals/", views.goal_list, name="goal_list"),
    path("goals/assign/", views.goal_assign, name="goal_assign"),

    path("appraisal/self/<int:cycle_id>/", views.self_appraisal, name="self_appraisal"),
    path(
        "appraisal/manager/<int:employee_id>/<int:cycle_id>/",
        views.manager_evaluation, name="manager_evaluation",
    ),

    path("hr/review/", views.hr_review_queue, name="hr_review_queue"),
    path("hr/review/<int:review_id>/", views.hr_review_detail, name="hr_review_detail"),
    path("hr/review/<int:review_id>/publish/", views.publish_final_rating, name="publish_final_rating"),

    path("recommend/promotion/<int:review_id>/", views.promotion_recommend, name="promotion_recommend"),
    path("recommend/increment/<int:review_id>/", views.increment_recommend, name="increment_recommend"),

    path("reports/<int:cycle_id>/", views.performance_report, name="performance_report"),
]
