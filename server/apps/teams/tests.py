from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.ideas.models import Idea
from .models import Team, TeamInvitation

User = get_user_model()

class TeamPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="StrongPass123!")
        self.other = User.objects.create_user(username="other", password="StrongPass123!")
        self.idea = Idea.objects.create(owner=self.owner, title="Test idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=self.idea, owner=self.owner, title="Private team", is_open=False)
        self.client = APIClient()
    def test_non_member_cannot_view_closed_team(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/")
        self.assertEqual(response.status_code, 404)
    def test_owner_can_view_closed_team(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/")
        self.assertEqual(response.status_code, 200)


class TeamInvitationPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="invite-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="invite-member", password="StrongPass123!")
        self.invited = User.objects.create_user(username="invite-target", password="StrongPass123!")
        self.other = User.objects.create_user(username="invite-other", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Invitation idea",
            summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Closed team", is_open=False)
        self.invitation = TeamInvitation.objects.create(
            team=self.team, invited_user=self.invited, invited_by=self.owner
        )
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/invitations/"

    def test_non_manager_cannot_list_private_team_invitations(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_only_invited_user_can_respond(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/teams/invitations/{self.invitation.public_id}/respond/",
            {"decision": "accept"}, format="json"
        )
        self.assertEqual(response.status_code, 404)

    def test_invited_user_can_accept_invitation(self):
        self.client.force_authenticate(self.invited)
        response = self.client.post(
            f"/api/v1/teams/invitations/{self.invitation.public_id}/respond/",
            {"decision": "accept"}, format="json"
        )
        self.assertEqual(response.status_code, 200)


class GuestPublicTeamBrowsingTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="public-team-owner", password="StrongPass123!")
        self.idea = Idea.objects.create(
            owner=self.owner, title="ایده تیم عمومی",
            summary="خلاصه", description="شرح",
        )
        self.open_team = Team.objects.create(
            idea=self.idea, owner=self.owner, title="تیم باز", is_open=True,
        )
        self.client = APIClient()

    def test_guest_can_list_and_view_open_teams(self):
        listing = self.client.get("/api/v1/teams/")
        detail = self.client.get(f"/api/v1/teams/{self.open_team.public_id}/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(detail.status_code, 200)

    def test_guest_cannot_create_team(self):
        response = self.client.post("/api/v1/teams/", {
            "title": "تیم مهمان", "idea": self.idea.id,
        }, format="json")
        self.assertEqual(response.status_code, 401)

    def test_guest_cannot_discover_closed_team(self):
        closed_team = Team.objects.create(
            idea=Idea.objects.create(
                owner=self.owner, title="ایده بسته", summary="خلاصه", description="شرح",
            ),
            owner=self.owner, title="تیم بسته", is_open=False,
        )
        listing = self.client.get("/api/v1/teams/")
        detail = self.client.get(f"/api/v1/teams/{closed_team.public_id}/")
        self.assertEqual(listing.status_code, 200)
        self.assertNotIn(str(closed_team.public_id), str(listing.data))
        self.assertEqual(detail.status_code, 404)
