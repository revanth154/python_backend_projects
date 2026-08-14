from django.contrib import admin
from .models import Project, Sprint, Task, SubTask, TaskComment, TaskAttachment, TimeLog
admin.site.register([Project, Sprint, Task, SubTask, TaskComment, TaskAttachment, TimeLog])
