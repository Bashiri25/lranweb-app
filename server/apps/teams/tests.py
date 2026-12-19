from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.ideas.models import Idea
from .models import Team, TeamMembership

User = get_user_model()

class TeamPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="StrongPass123!")
        self.other = User.objects.create_user(username="other", password="StrongPass123!")
        self.idea = Idea.objects.create(owner=self.owner, title="Test idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=self.idea, owner=self.owner, name="Private team", visibility="private")
        self.client = APIClient()
    def test_non_member_cannot_view_private_team(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/")
        self.assertIn(response.status_code, [403, 404])
    def test_owner_can_view_private_team(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/")
        self.assertEqual(response.status_code, 200)
