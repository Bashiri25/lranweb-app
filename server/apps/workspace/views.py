from django.db.models import Q
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from apps.teams.models import TeamMembership, TeamRole
from apps.ideas.models import Idea
from .models import Workspace, Task, Milestone
from .serializers import WorkspaceSerializer, TaskSerializer, MilestoneSerializer

def can_access_workspace(user, workspace):
    return workspace.owner_id == user.id or TeamMembership.objects.filter(
        team__idea=workspace.idea, user=user
    ).exists()

class WorkspaceListCreateView(generics.ListCreateAPIView):
    serializer_class = WorkspaceSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Workspace.objects.filter(
            Q(owner=self.request.user) | Q(idea__team__memberships__user=self.request.user)
        ).distinct().select_related("idea")
    def perform_create(self, serializer):
        idea_id = self.request.data.get("idea")
        try: idea = Idea.objects.get(id=idea_id, owner=self.request.user)
        except (Idea.DoesNotExist, ValueError, TypeError):
            raise PermissionDenied("فقط مالک ایده می‌تواند فضای کاری بسازد.")
        serializer.save(owner=self.request.user, idea=idea, title=idea.title)

class TaskListCreateView(generics.ListCreateAPIView):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Task.objects.filter(
            Q(workspace__owner=self.request.user) |
            Q(workspace__idea__team__memberships__user=self.request.user)
        ).distinct().select_related("assigned_to", "workspace")
    def perform_create(self, serializer):
        workspace = serializer.validated_data["workspace"]
        if not can_access_workspace(self.request.user, workspace):
            raise PermissionDenied("به این فضای کاری دسترسی نداری.")
        assigned = serializer.validated_data.get("assigned_to")
        if assigned and not can_access_workspace(assigned, workspace):
            raise PermissionDenied("مسئول کار باید عضو تیم پروژه باشد.")
        serializer.save(created_by=self.request.user)

class TaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "public_id"
    def get_queryset(self):
        return Task.objects.filter(
            Q(workspace__owner=self.request.user) |
            Q(workspace__idea__team__memberships__user=self.request.user)
        ).distinct().select_related("assigned_to", "workspace")
    def perform_update(self, serializer):
        task = self.get_object()
        membership = TeamMembership.objects.filter(team__idea=task.workspace.idea, user=self.request.user).first()
        if task.workspace.owner_id != self.request.user.id and not (membership and membership.role in [TeamRole.OWNER, TeamRole.LEAD]):
            raise PermissionDenied("فقط مالک فضای کاری یا سرپرست تیم می‌تواند کارها را ویرایش کند.")
        assigned = serializer.validated_data.get("assigned_to", task.assigned_to)
        if assigned and not can_access_workspace(assigned, task.workspace):
            raise PermissionDenied("مسئول کار باید عضو تیم پروژه باشد.")
        serializer.save()

    def perform_destroy(self, instance):
        membership = TeamMembership.objects.filter(
            team__idea=instance.workspace.idea, user=self.request.user
        ).first()
        if instance.workspace.owner_id != self.request.user.id and not (
            membership and membership.role in [TeamRole.OWNER, TeamRole.LEAD]
        ):
            raise PermissionDenied("فقط مالک فضای کاری یا سرپرست تیم می‌تواند کار را حذف کند.")
        instance.delete()

class MilestoneListCreateView(generics.ListCreateAPIView):
    serializer_class = MilestoneSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Milestone.objects.filter(
            Q(workspace__owner=self.request.user) |
            Q(workspace__idea__team__memberships__user=self.request.user)
        ).distinct()
    def perform_create(self, serializer):
        workspace = serializer.validated_data["workspace"]
        if not can_access_workspace(self.request.user, workspace):
            raise PermissionDenied("به این فضای کاری دسترسی نداری.")
        serializer.save()
