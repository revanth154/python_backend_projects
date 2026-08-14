from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import *

router = DefaultRouter()
router.register("projects", ProjectViewSet)
router.register("sprints", SprintViewSet)
router.register("tasks", TaskViewSet)
router.register("subtasks", SubTaskViewSet)
router.register("comments", TaskCommentViewSet)
router.register("attachments", TaskAttachmentViewSet)
router.register("timelogs", TimeLogViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("reports/sprint/<int:sprint_id>/burndown/", sprint_burndown),
    path("reports/team-workload/", team_workload),
    path("reports/time-tracking/", time_tracking_report),
]
