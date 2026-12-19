from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.ideas.models import Idea
from apps.notifications.models import Notification
from .models import Team, TeamInvitation, TeamMembership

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



    def test_team_invitation_creates_notification_for_invited_user(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.url,
            {"invited_user": self.invited.pk, "message": "به تیم ما بپیوند"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        notification = Notification.objects.get(recipient=self.invited)
        self.assertEqual(notification.notification_type, Notification.Type.TEAM)
        self.assertEqual(notification.actor, self.owner)
        self.assertEqual(notification.target_type, "team_invitation")
        self.assertEqual(notification.target_id, response.data["public_id"])

class TeamMembershipLifecycleTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="team-lifecycle-owner", password="StrongPass123!")
        self.invited = User.objects.create_user(username="team-lifecycle-invited", password="StrongPass123!")
        self.idea = Idea.objects.create(
            owner=self.owner,
            title="Team lifecycle idea",
            summary="Summary",
            description="Description",
        )
        self.client = APIClient()

    def test_team_creator_is_added_as_owner_member(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/v1/teams/",
            {
                "idea": self.idea.pk,
                "title": "New team",
                "description": "A new team",
                "collaboration_type": "remote",
                "is_open": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        team = Team.objects.get(public_id=response.data["public_id"])
        membership = TeamMembership.objects.get(team=team, user=self.owner)
        self.assertEqual(membership.role, "owner")
        self.assertEqual(team.memberships.count(), 1)

    def test_accepting_invitation_creates_one_member_record(self):
        team = Team.objects.create(idea=self.idea, owner=self.owner, title="Invite team")
        invitation = TeamInvitation.objects.create(
            team=team,
            invited_user=self.invited,
            invited_by=self.owner,
        )
        self.client.force_authenticate(self.invited)
        response = self.client.post(
            f"/api/v1/teams/invitations/{invitation.public_id}/respond/",
            {"decision": "accept"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            TeamMembership.objects.filter(team=team, user=self.invited).count(),
            1,
        )
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, TeamInvitation.Status.ACCEPTED)

    def test_declined_invitation_does_not_create_membership(self):
        team = Team.objects.create(idea=self.idea, owner=self.owner, title="Decline team")
        invitation = TeamInvitation.objects.create(
            team=team,
            invited_user=self.invited,
            invited_by=self.owner,
        )
        self.client.force_authenticate(self.invited)
        response = self.client.post(
            f"/api/v1/teams/invitations/{invitation.public_id}/respond/",
            {"decision": "decline"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TeamMembership.objects.filter(team=team, user=self.invited).exists())
