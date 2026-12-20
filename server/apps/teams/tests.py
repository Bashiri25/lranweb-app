from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from apps.ideas.models import Idea, IdeaStatus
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
        self.assertEqual(response.status_code, 404)
        missing = self.client.get(
            "/api/v1/teams/00000000-0000-0000-0000-000000000001/invitations/"
        )
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(response.data, missing.data)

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
            status=IdeaStatus.PUBLISHED, visibility="public",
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

from apps.messaging.models import Conversation, Participant
from .models import TeamMembership, TeamRole


class TeamMemberRemovalRevokesChatTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="remove-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="remove-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="remove-outsider", password="StrongPass123!")
        idea = Idea.objects.create(
            owner=self.owner, title="Removal idea", summary="Summary", description="Description"
        )
        self.team = Team.objects.create(idea=idea, owner=self.owner, title="Removal team")
        TeamMembership.objects.create(team=self.team, user=self.member, role=TeamRole.MEMBER)
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="Removal team chat",
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=self.team.public_id,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        self.member_participant = Participant.objects.create(
            conversation=self.conversation, user=self.member, is_active=True
        )
        self.client = APIClient()
        self.url = f"/api/v1/teams/{self.team.public_id}/members/{self.member.public_id}/"

    def test_owner_removal_immediately_revokes_team_chat_participant(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 204)
        self.member_participant.refresh_from_db()
        self.assertFalse(self.member_participant.is_active)
        self.assertFalse(TeamMembership.objects.filter(team=self.team, user=self.member).exists())

    def test_non_manager_cannot_remove_team_member(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 404)
        self.assertTrue(TeamMembership.objects.filter(team=self.team, user=self.member).exists())

    def test_member_cannot_read_team_chat_after_removal(self):
        self.client.force_authenticate(self.owner)
        self.client.delete(self.url)
        self.client.force_authenticate(self.member)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 404)


class OpenTeamPrivateIdeaPrivacyTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="hidden-idea-team-owner", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="hidden-idea-team-outsider", password="StrongPass123!")
        self.private_idea = Idea.objects.create(
            owner=self.owner,
            title="ایده منتشرنشده محرمانه",
            summary="خلاصه محرمانه",
            description="شرح محرمانه",
            status=IdeaStatus.DRAFT,
            visibility="private",
        )
        self.open_team = Team.objects.create(
            idea=self.private_idea,
            owner=self.owner,
            title="تیم متصل به ایده محرمانه",
            is_open=True,
        )
        self.client = APIClient()

    def test_guest_cannot_discover_open_team_for_private_idea(self):
        listing = self.client.get("/api/v1/teams/")
        detail = self.client.get(f"/api/v1/teams/{self.open_team.public_id}/")
        self.assertEqual(listing.status_code, 200)
        self.assertNotIn(str(self.open_team.public_id), str(listing.data))
        self.assertEqual(detail.status_code, 404)

    def test_authenticated_non_member_cannot_discover_open_team_for_private_idea(self):
        self.client.force_authenticate(self.outsider)
        listing = self.client.get("/api/v1/teams/")
        detail = self.client.get(f"/api/v1/teams/{self.open_team.public_id}/")
        self.assertEqual(listing.status_code, 200)
        self.assertNotIn(str(self.open_team.public_id), str(listing.data))
        self.assertEqual(detail.status_code, 404)

    def test_owner_can_still_access_own_open_team_for_private_idea(self):
        self.client.force_authenticate(self.owner)
        detail = self.client.get(f"/api/v1/teams/{self.open_team.public_id}/")
        self.assertEqual(detail.status_code, 200)

    def test_authenticated_non_member_cannot_discover_open_team_for_private_idea_detail(self):
        self.client.force_authenticate(self.outsider)
        detail = self.client.get(f"/api/v1/teams/{self.open_team.public_id}/")
        self.assertEqual(detail.status_code, 404)
