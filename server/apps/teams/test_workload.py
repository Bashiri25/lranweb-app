from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.ideas.models import Idea
from .models import Team, TeamMembership, TeamTask


class TeamWorkloadViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="workload-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="workload-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="workload-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="workload-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Workload idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Workload team")
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/workload/"

    def test_manager_sees_estimated_workload_and_overlapping_schedule(self):
        start = timezone.now() + timedelta(days=1)
        first = TeamTask.objects.create(
            team=self.team, title="Task A", assignee=self.member, created_by=self.owner,
            planned_start_at=start, estimated_minutes=90,
        )
        second = TeamTask.objects.create(
            team=self.team, title="Task B", assignee=self.member, created_by=self.owner,
            planned_start_at=start + timedelta(minutes=60), estimated_minutes=60,
        )
        TeamTask.objects.create(
            team=self.team, title="Unassigned task", created_by=self.owner, estimated_minutes=30,
        )
        self.client.force_authenticate(self.lead)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["summary"]["active_tasks"], 3)
        self.assertEqual(response.data["summary"]["unassigned_tasks"], 1)
        self.assertEqual(response.data["summary"]["schedule_conflicts"], 1)
        conflict = response.data["conflicts"][0]
        self.assertEqual(conflict["overlap_minutes"], 30)
        self.assertEqual(conflict["first_task"]["public_id"], str(first.public_id))
        self.assertEqual(conflict["second_task"]["public_id"], str(second.public_id))
        member_row = next(row for row in response.data["members"] if row["user_id"] == str(self.member.public_id))
        self.assertEqual(member_row["estimated_minutes"], 150)
        self.assertEqual(member_row["scheduled_tasks"], 2)

    def test_completed_and_cancelled_tasks_are_excluded_from_workload(self):
        TeamTask.objects.create(team=self.team, title="Done", assignee=self.member, created_by=self.owner, status="done")
        TeamTask.objects.create(team=self.team, title="Cancelled", assignee=self.member, created_by=self.owner, status="cancelled")
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["summary"]["active_tasks"], 0)

    def test_regular_member_cannot_view_manager_workload(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_outsider_cannot_view_team_workload(self):
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.url).status_code, 404)
