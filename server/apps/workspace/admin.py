from django.contrib import admin
from .models import Workspace, Task, Milestone
admin.site.register(Workspace)
admin.site.register(Task)
admin.site.register(Milestone)
