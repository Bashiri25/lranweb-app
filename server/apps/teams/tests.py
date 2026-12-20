from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.ideas.models import Idea
from apps.notifications.models import Notification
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
        self.assertTrue(Notification.objects.filter(
            recipient=self.owner,
            actor=self.invited,
            notification_type=Notification.Type.TEAM,
            target_type="team_invitation",
            target_id=str(self.invitation.public_id),
        ).exists())

    def test_creating_invitation_notifies_only_invited_user(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {
            "invited_user": self.other.id,
            "message": "لطفاً به تیم ما بپیوند."
        }, format="json")
        self.assertEqual(response.status_code, 201)
        invitation_id = response.data["public_id"]
        self.assertTrue(Notification.objects.filter(
            recipient=self.other,
            actor=self.owner,
            notification_type=Notification.Type.TEAM,
            target_type="team_invitation",
            target_id=invitation_id,
        ).exists())
        self.assertFalse(Notification.objects.filter(
            recipient=self.invited,
            target_id=invitation_id,
        ).exists())

    def test_declining_invitation_notifies_inviter(self):
        self.client.force_authenticate(self.invited)
        response = self.client.post(
            f"/api/v1/teams/invitations/{self.invitation.public_id}/respond/",
            {"decision": "decline"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Notification.objects.filter(
            recipient=self.owner,
            actor=self.invited,
            target_type="team_invitation",
            target_id=str(self.invitation.public_id),
            title="پاسخ به دعوت‌نامه تیم",
        ).exists())
