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


class TeamManagementTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="team-manage-owner", password="StrongPass123!")
        self.lead = User.objects.create_user(username="team-manage-lead", password="StrongPass123!")
        self.member = User.objects.create_user(username="team-manage-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="team-manage-outsider", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Manage idea", summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Manage team", is_open=False)
        TeamMembership.objects.create(team=self.team, user=self.owner, role="owner")
        TeamMembership.objects.create(team=self.team, user=self.lead, role="lead")
        TeamMembership.objects.create(team=self.team, user=self.member, role="member")
        self.client = APIClient()

    def test_private_team_members_visible_only_to_members(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/members/")
        self.assertEqual(response.status_code, 404)
        self.client.force_authenticate(self.member)
        response = self.client.get(f"/api/v1/teams/{self.team.public_id}/members/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)
        self.assertEqual(len(response.data["results"]), 3)

    def test_owner_can_change_member_role(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/v1/teams/{self.team.public_id}/members/{self.member.public_id}/role/",
            {"role": "lead"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        membership = TeamMembership.objects.get(team=self.team, user=self.member)
        self.assertEqual(membership.role, "lead")

    def test_member_cannot_promote_self_or_change_roles(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(
            f"/api/v1/teams/{self.team.public_id}/members/{self.member.public_id}/role/",
            {"role": "lead"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_lead_can_remove_member_but_not_another_lead(self):
        self.client.force_authenticate(self.lead)
        removed = self.client.delete(
            f"/api/v1/teams/{self.team.public_id}/members/{self.member.public_id}/"
        )
        self.assertEqual(removed.status_code, 200)
        self.assertFalse(TeamMembership.objects.filter(team=self.team, user=self.member).exists())

        self.client.force_authenticate(self.owner)
        self.client.patch(
            f"/api/v1/teams/{self.team.public_id}/members/{self.lead.public_id}/role/",
            {"role": "member"},
            format="json",
        )
        self.client.force_authenticate(self.lead)
        forbidden = self.client.delete(
            f"/api/v1/teams/{self.team.public_id}/members/{self.owner.public_id}/"
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_owner_transfer_is_atomic_and_previous_owner_becomes_member(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/teams/{self.team.public_id}/transfer-ownership/",
            {"user_id": str(self.member.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.team.refresh_from_db()
        self.assertEqual(self.team.owner, self.member)
        self.assertEqual(TeamMembership.objects.get(team=self.team, user=self.member).role, "owner")
        self.assertEqual(TeamMembership.objects.get(team=self.team, user=self.owner).role, "member")

    def test_owner_must_transfer_before_leaving(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(f"/api/v1/teams/{self.team.public_id}/leave/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(TeamMembership.objects.filter(team=self.team, user=self.owner).exists())

    def test_member_can_leave_team(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(f"/api/v1/teams/{self.team.public_id}/leave/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TeamMembership.objects.filter(team=self.team, user=self.member).exists())


class TeamInvitationNotificationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="team-notify-owner", password="StrongPass123!")
        self.invited = User.objects.create_user(username="team-notify-invited", password="StrongPass123!")
        idea = Idea.objects.create(
            owner=self.owner,
            title="Notify idea",
            summary="Summary",
            description="Description",
        )
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Notify team")
        TeamMembership.objects.create(team=self.team, user=self.owner, role="owner")
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/invitations/"

    def test_team_invitation_creates_in_app_notification(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.url,
            {"invited_user": self.invited.pk, "message": "به تیم ما بپیوند."},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        notification = Notification.objects.get(recipient=self.invited)
        self.assertEqual(notification.actor, self.owner)
        self.assertEqual(notification.notification_type, Notification.Type.TEAM)
        self.assertEqual(notification.target_type, "team_invitation")
        self.assertEqual(notification.target_id, str(response.data["public_id"]))
        self.assertIn("Notify team", notification.title)

    def test_reinviting_after_decline_creates_a_fresh_notification(self):
        existing = TeamInvitation.objects.create(
            team=self.team,
            invited_user=self.invited,
            invited_by=self.owner,
            status=TeamInvitation.Status.DECLINED,
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.url,
            {"invited_user": self.invited.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        existing.refresh_from_db()
        self.assertEqual(existing.status, TeamInvitation.Status.PENDING)
        self.assertEqual(Notification.objects.filter(recipient=self.invited).count(), 1)
        self.assertEqual(Notification.objects.get(recipient=self.invited).target_id, str(existing.public_id))

    def test_existing_pending_invitation_does_not_duplicate_notification(self):
        TeamInvitation.objects.create(
            team=self.team,
            invited_user=self.invited,
            invited_by=self.owner,
            status=TeamInvitation.Status.PENDING,
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.url,
            {"invited_user": self.invited.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Notification.objects.filter(recipient=self.invited).exists())
