from django.urls import path
from .views import WorkspaceListCreateView, TaskListCreateView, TaskDetailView, MilestoneListCreateView

urlpatterns = [
    path("", WorkspaceListCreateView.as_view(), name="workspace-list-create"),
    path("tasks/", TaskListCreateView.as_view(), name="task-list-create"),
    path("tasks/<uuid:public_id>/", TaskDetailView.as_view(), name="task-detail"),
    path("milestones/", MilestoneListCreateView.as_view(), name="milestone-list-create"),
]
