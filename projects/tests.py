from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import Project, Sprint, Task, SubTask, TimeLog
from django.core.exceptions import ValidationError
from datetime import date

class ProjectTaskTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="manager", password="x")
        self.project = Project.objects.create(name="Demo", manager=self.user)
        self.sprint = Sprint.objects.create(project=self.project, name="Sprint 1",
                                            start_date=date.today(), end_date=date.today())
        self.task = Task.objects.create(sprint=self.sprint, title="Task",
                                        assignee=self.user)

    def test_progress(self):
        self.assertEqual(self.project.progress, 0)
        self.task.status = "DONE"
        self.task.save()
        self.assertEqual(self.project.progress, 100)

    def test_task_requires_completed_subtasks(self):
        SubTask.objects.create(task=self.task, title="Sub", assignee=self.user)
        self.task.status = "DONE"
        with self.assertRaises(ValidationError):
            self.task.full_clean()

    def test_time_limit(self):
        TimeLog.objects.create(task=self.task, employee=self.user, date=date.today(), hours=20)
        log = TimeLog(task=self.task, employee=self.user, date=date.today(), hours=5)
        with self.assertRaises(ValidationError):
            log.full_clean()
