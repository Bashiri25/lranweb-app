from rest_framework.test import APITestCase


class GuestWorkspacePrivacyTests(APITestCase):
    def test_guest_cannot_list_or_create_workspaces(self):
        listing = self.client.get("/api/v1/workspace/")
        create = self.client.post("/api/v1/workspace/", {"title": "فضای مهمان"}, format="json")
        self.assertEqual(listing.status_code, 401)
        self.assertEqual(create.status_code, 401)

    def test_guest_cannot_access_tasks_or_milestones(self):
        tasks = self.client.get("/api/v1/workspace/tasks/")
        milestones = self.client.get("/api/v1/workspace/milestones/")
        self.assertEqual(tasks.status_code, 401)
        self.assertEqual(milestones.status_code, 401)

from django.contrib.auth import get_user_model
from apps.ideas.models import Idea
from apps.teams.models import Team, TeamMembership, TeamRole
from .models import Workspace, Task

User = get_user_model()


class TaskDeletionAuthorizationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="workspace-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="workspace-member", password="StrongPass123!")
        self.lead = User.objects.create_user(username="workspace-lead", password="StrongPass123!")
        idea = Idea.objects.create(
            owner=self.owner, title="Workspace idea", summary="Summary", description="Description"
        )
        team = Team.objects.create(idea=idea, owner=self.owner, title="Workspace team")
        TeamMembership.objects.create(team=team, user=self.member, role=TeamRole.MEMBER)
        TeamMembership.objects.create(team=team, user=self.lead, role=TeamRole.LEAD)
        workspace = Workspace.objects.create(idea=idea, owner=self.owner, title="Workspace")
        self.task = Task.objects.create(
            workspace=workspace, title="Protected task", created_by=self.owner
        )
        self.url = "/api/v1/workspace/tasks/" + str(self.task.public_id) + "/"

    def test_regular_team_member_cannot_delete_task(self):
        self.client.force_authenticate(self.member)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_team_lead_can_delete_task(self):
        self.client.force_authenticate(self.lead)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_workspace_owner_can_delete_task(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 204)
