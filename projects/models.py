from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone

User = settings.AUTH_USER_MODEL

class Project(models.Model):
    STATUS_CHOICES = [("ACTIVE","Active"),("ARCHIVED","Archived"),("CLOSED","Closed")]
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    manager = models.ForeignKey(User, on_delete=models.PROTECT, related_name="managed_projects")
    members = models.ManyToManyField(User, blank=True, related_name="project_memberships")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def progress(self):
        tasks = self.tasks.count()
        return round(self.tasks.filter(status="DONE").count() * 100 / tasks, 2) if tasks else 0

    def clean(self):
        if self.pk:
            old = Project.objects.get(pk=self.pk)
            if old.status == "ARCHIVED" and self.status != "ARCHIVED":
                raise ValidationError("Archived projects are read-only.")

    def __str__(self): return self.name

class Sprint(models.Model):
    STATUS_CHOICES = [("PLANNED","Planned"),("ACTIVE","Active"),("CLOSED","Closed")]
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="sprints")
    name = models.CharField(max_length=200)
    goal = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PLANNED")
    start_date = models.DateField()
    end_date = models.DateField()

    def __str__(self): return f"{self.project.name} - {self.name}"

class Task(models.Model):
    STATUS_CHOICES = [("TODO","To Do"),("IN_PROGRESS","In Progress"),("REVIEW","Review"),("DONE","Done")]
    PRIORITY_CHOICES = [("LOW","Low"),("MEDIUM","Medium"),("HIGH","High"),("CRITICAL","Critical")]
    sprint = models.ForeignKey(Sprint, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=250)
    description = models.TextField(blank=True)
    assignee = models.ForeignKey(User, on_delete=models.PROTECT, related_name="assigned_tasks")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="MEDIUM")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="TODO")
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if self.sprint_id:
            if self.sprint.status == "CLOSED":
                raise ValidationError("Closed sprints cannot accept new tasks.")

            if self.sprint.project.status == "ARCHIVED":
                raise ValidationError("Archived projects are read-only.")

        # Check subtasks only after the Task has been saved
        if self.pk and self.status == "DONE":
            if self.subtasks.exclude(status="DONE").exists():
                raise ValidationError(
                    "All subtasks must be completed before task completion."
                )


class SubTask(models.Model):
    STATUS_CHOICES = [("TODO","To Do"),("IN_PROGRESS","In Progress"),("DONE","Done")]
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="subtasks")
    title = models.CharField(max_length=250)
    assignee = models.ForeignKey(User, on_delete=models.PROTECT, related_name="assigned_subtasks")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="TODO")
    due_date = models.DateField(null=True, blank=True)
class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(User, on_delete=models.PROTECT)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class TaskAttachment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="attachments")
    uploaded_by = models.ForeignKey(User, on_delete=models.PROTECT)
    file = models.FileField(upload_to="task_attachments/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

class TimeLog(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="time_logs")
    employee = models.ForeignKey(User, on_delete=models.PROTECT, related_name="time_logs")
    date = models.DateField(default=timezone.localdate)
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    description = models.CharField(max_length=500, blank=True)

    def clean(self):
        total = TimeLog.objects.filter(employee=self.employee, date=self.date).exclude(pk=self.pk).aggregate(
            total=Sum("hours")
        )["total"] or 0
        if total + self.hours > 24:
            raise ValidationError("Time logs cannot exceed 24 hours per employee per day.")
