from django.db.models import Sum
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import Project, Sprint, Task, SubTask, TaskComment, TaskAttachment, TimeLog
from .serializers import *

class ProjectViewSet(viewsets.ModelViewSet):
    authentication_classes = []  # Disable authentication for this viewset
    permission_classes = [AllowAny]
    queryset = Project.objects.all().prefetch_related("tasks")
    serializer_class = ProjectSerializer

    def perform_create(self, serializer):
        serializer.save(manager=self.request.user)

    def perform_update(self, serializer):
        if self.get_object().status == "ARCHIVED":
            return Response({"detail":"Archived projects are read-only."}, status=400)
        serializer.save()

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        project = self.get_object()
        if project.manager_id != request.user.id:
            return Response({"detail":"Only the Project Manager can close projects."}, status=403)
        project.status = "CLOSED"; project.save()
        return Response(ProjectSerializer(project).data)

class SprintViewSet(viewsets.ModelViewSet):
    queryset = Sprint.objects.all()
    serializer_class = SprintSerializer

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all().select_related("sprint","assignee").prefetch_related("subtasks")
    serializer_class = TaskSerializer

    @action(detail=True, methods=["put"], url_path="status")
    def update_status(self, request, pk=None):
        task = self.get_object()
        new_status = request.data.get("status")
        if new_status == "DONE" and task.subtasks.exclude(status="DONE").exists():
            return Response({"detail":"Complete all subtasks first."}, status=400)
        task.status = new_status
        task.save()
        return Response(self.get_serializer(task).data)

    @action(detail=True, methods=["post"])
    def comments(self, request, pk=None):
        data = request.data.copy(); data["task"] = pk; data["author"] = request.user.id
        s = TaskCommentSerializer(data=data); s.is_valid(raise_exception=True); s.save()
        return Response(s.data, status=201)

    @action(detail=True, methods=["post"])
    def attachments(self, request, pk=None):
        data = request.data.copy(); data["task"] = pk; data["uploaded_by"] = request.user.id
        s = TaskAttachmentSerializer(data=data); s.is_valid(raise_exception=True); s.save()
        return Response(s.data, status=201)

    @action(detail=True, methods=["post"])
    def timelog(self, request, pk=None):
        data = request.data.copy(); data["task"] = pk; data["employee"] = request.user.id
        s = TimeLogSerializer(data=data); s.is_valid(raise_exception=True); s.save()
        return Response(s.data, status=201)

class SubTaskViewSet(viewsets.ModelViewSet):
    queryset = SubTask.objects.all()
    serializer_class = SubTaskSerializer

class TaskCommentViewSet(viewsets.ModelViewSet):
    queryset = TaskComment.objects.all()
    serializer_class = TaskCommentSerializer

class TaskAttachmentViewSet(viewsets.ModelViewSet):
    queryset = TaskAttachment.objects.all()
    serializer_class = TaskAttachmentSerializer

class TimeLogViewSet(viewsets.ModelViewSet):
    queryset = TimeLog.objects.all()
    serializer_class = TimeLogSerializer

@api_view(["POST"])
@permission_classes([AllowAny])
def sprint_burndown(request, sprint_id):
    sprint = Sprint.objects.get(pk=sprint_id)
    rows = []
    for task in sprint.tasks.all():
        rows.append({"task": task.id, "title": task.title, "status": task.status})
    return Response({"sprint": sprint.name, "data": rows})

@api_view(["POST"])
@permission_classes([AllowAny])
def team_workload(request):
    rows = []
    for user_id in Task.objects.values_list("assignee", flat=True).distinct():
        qs = Task.objects.filter(assignee_id=user_id)
        rows.append({"employee_id": user_id, "total_tasks": qs.count(),
                     "open_tasks": qs.exclude(status="DONE").count()})
    return Response(rows)

@api_view(["POST"])
@permission_classes([AllowAny])
def time_tracking_report(request):
    rows = list(TimeLog.objects.values("employee","date").annotate(hours=Sum("hours")).order_by("date"))
    return Response(rows)
