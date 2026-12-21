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

    def test_invitation_cannot_be_accepted_twice(self):
        self.client.force_authenticate(self.invited)
        url = f"/api/v1/teams/invitations/{self.invitation.public_id}/respond/"
        first = self.client.post(url, {"decision": "accept"}, format="json")
        self.assertEqual(first.status_code, 200)
        second = self.client.post(url, {"decision": "accept"}, format="json")
        self.assertEqual(second.status_code, 400)
        from .models import TeamMembership
        self.assertEqual(
            TeamMembership.objects.filter(team=self.team, user=self.invited).count(),
            1,
        )


class TeamMemberRemovalTests(TestCase):
    def setUp(self):
        from apps.messaging.models import Conversation, Participant
        from .models import TeamMembership
        self.owner = User.objects.create_user(username="remove-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="remove-member", password="StrongPass123!")
        idea = Idea.objects.create(owner=self.owner, title="Removal idea",
            summary="Summary", description="Description")
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Removal team")
        TeamMembership.objects.create(team=self.team, user=self.member)
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="Private team chat",
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=self.team.public_id,
        )
        self.participant = Participant.objects.create(
            conversation=self.conversation, user=self.member, is_active=True
        )
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/members/{self.member.public_id}/"

    def test_owner_removal_revokes_membership_and_chat_participant(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 200)
        from apps.messaging.models import Participant
        from .models import TeamMembership
        self.assertFalse(TeamMembership.objects.filter(team=self.team, user=self.member).exists())
        self.participant.refresh_from_db()
        self.assertFalse(self.participant.is_active)

    def test_non_owner_cannot_remove_team_member(self):
        other = User.objects.create_user(username="remove-other", password="StrongPass123!")
        self.client.force_authenticate(other)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 403)
        from .models import TeamMembership
        self.assertTrue(TeamMembership.objects.filter(team=self.team, user=self.member).exists())


    def test_rejoining_member_gets_active_team_chat_participant_again(self):
        from apps.teams.models import TeamMembership
        from apps.messaging.models import Participant
        TeamMembership.objects.filter(team=self.team, user=self.member).delete()
        self.participant.is_active = False
        self.participant.save(update_fields=["is_active"])
        TeamMembership.objects.create(team=self.team, user=self.member)
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/conversations/team/{self.team.public_id}/", {}, format="json"
        )
        # Route is verified separately in messaging URL configuration.
        self.assertIn(response.status_code, (200, 201))
        self.participant.refresh_from_db()
        self.assertTrue(self.participant.is_active)
