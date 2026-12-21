from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import CommunityGroup, Conversation, Message, Participant
from apps.notifications.models import Notification
from apps.ideas.models import Idea
from apps.teams.models import Team, TeamMembership

User = get_user_model()


class CommunityGroupTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="group-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="group-member", password="Strong-pass-928!")
        self.client.force_authenticate(self.owner)

    def test_user_can_create_group_and_become_first_member(self):
        response = self.client.post("/api/v1/messaging/community/groups/create/", {
            "title": "گروه برنامه‌نویسان",
            "description": "گفتگو درباره برنامه‌نویسی",
            "group_type": "professional",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        group = CommunityGroup.objects.get(conversation__public_id=response.data["public_id"])
        self.assertEqual(group.created_by, self.owner)
        self.assertEqual(group.description, "گفتگو درباره برنامه‌نویسی")
        self.assertTrue(Participant.objects.filter(conversation=group.conversation, user=self.owner).exists())

    def test_user_can_join_active_group(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه عمومی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(conversation=conversation, created_by=self.owner)
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Participant.objects.filter(conversation=conversation, user=self.member, is_active=True).exists())

    def test_inactive_group_cannot_be_joined(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه بسته",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(conversation=conversation, created_by=self.owner, is_active=False)
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Participant.objects.filter(conversation=conversation, user=self.member).exists())


class PersonalizedSuggestionsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="suggest-user", password="Strong-pass-928!", city="کرج")
        self.client.force_authenticate(self.user)

    def test_suggestions_are_off_by_default(self):
        response = self.client.get("/api/v1/messaging/community/suggestions/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["enabled"])
        self.assertEqual(response.data["groups"], [])

    def test_user_can_enable_and_disable_personalized_suggestions(self):
        update = self.client.patch("/api/v1/accounts/me/", {
            "allow_personalized_recommendations": True,
        }, format="json")
        self.assertEqual(update.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.allow_personalized_recommendations)

        disable = self.client.patch("/api/v1/accounts/me/", {
            "allow_personalized_recommendations": False,
        }, format="json")
        self.assertEqual(disable.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.allow_personalized_recommendations)


class MessagePrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="message-owner", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="message-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گفتگوی خصوصی",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Message.objects.create(conversation=self.conversation, sender=self.owner, body="پیام محرمانه")

    def test_non_participant_cannot_read_messages(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 404)

    def test_participant_can_read_messages(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_new_message_notifies_only_other_active_participants(self):
        recipient = User.objects.create_user(username="message-recipient", password="Strong-pass-928!")
        inactive = User.objects.create_user(username="message-inactive", password="Strong-pass-928!")
        Participant.objects.create(conversation=self.conversation, user=recipient, is_active=True)
        Participant.objects.create(conversation=self.conversation, user=inactive, is_active=False)

        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/",
            {"body": "سلام، این یک پیام آزمایشی است."},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        notification = Notification.objects.get(
            recipient=recipient, actor=self.owner,
            notification_type=Notification.Type.MESSAGE,
            target_type="conversation", target_id=str(self.conversation.public_id),
        )
        self.assertEqual(notification.title, "پیام جدید")
        self.assertNotIn("پیام آزمایشی", notification.body)
        self.assertFalse(Notification.objects.filter(recipient=self.owner).exists())
        self.assertFalse(Notification.objects.filter(recipient=inactive).exists())

    def test_non_participant_cannot_trigger_message_notifications(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/",
            {"body": "پیام غیرمجاز"}, format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Notification.objects.filter(
            notification_type=Notification.Type.MESSAGE,
            target_id=str(self.conversation.public_id),
        ).exists())


    def test_rejoining_group_hides_messages_from_previous_membership(self):
        group_conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه آزمایشی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=group_conversation,
            created_by=self.owner,
            is_active=True,
        )
        participant = Participant.objects.create(
            conversation=group_conversation,
            user=self.other,
            is_active=True,
        )
        old_message = Message.objects.create(
            conversation=group_conversation,
            sender=self.other,
            body="پیام پیش از خروج",
        )
        participant.is_active = False
        participant.save(update_fields=["is_active"])

        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{group_conversation.public_id}/join/",
            {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        participant.refresh_from_db()
        self.assertGreater(participant.joined_at, old_message.created_at)

        history = self.client.get(
            f"/api/v1/messaging/conversations/{group_conversation.public_id}/messages/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data["results"], [])

        direct_edit = self.client.post(
            f"/api/v1/messaging/messages/{old_message.public_id}/",
            {"body": "تغییر غیرمجاز"},
            format="json",
        )
        self.assertEqual(direct_edit.status_code, 404)

    def test_conversation_list_reports_unread_count_and_read_endpoint_clears_it(self):
        recipient = User.objects.create_user(
            username="unread-recipient", password="Strong-pass-928!"
        )
        Participant.objects.create(conversation=self.conversation, user=recipient)
        Message.objects.create(
            conversation=self.conversation,
            sender=recipient,
            body="پیام خوانده‌نشده",
        )
        self.client.force_authenticate(self.owner)

        listing = self.client.get("/api/v1/messaging/conversations/")
        self.assertEqual(listing.status_code, 200)
        conversation_data = next(
            item for item in listing.data["results"]
            if item["public_id"] == str(self.conversation.public_id)
        )
        self.assertEqual(conversation_data["unread_count"], 1)

        read = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/read/",
            {}, format="json"
        )
        self.assertEqual(read.status_code, 200)
        self.assertEqual(read.data["unread_count"], 0)

        refreshed = self.client.get("/api/v1/messaging/conversations/")
        refreshed_data = next(
            item for item in refreshed.data["results"]
            if item["public_id"] == str(self.conversation.public_id)
        )
        self.assertEqual(refreshed_data["unread_count"], 0)



class TeamConversationMembershipAccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="team-chat-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="team-chat-member", password="Strong-pass-928!")
        self.idea = Idea.objects.create(
            owner=self.owner, title="Team chat idea",
            summary="Summary", description="Description"
        )
        self.team = Team.objects.create(
            idea=self.idea, owner=self.owner, title="Team chat"
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="Team conversation",
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=self.team.public_id,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        TeamMembership.objects.create(team=self.team, user=self.member)
        Message.objects.create(
            conversation=self.conversation, sender=self.owner, body="Private team update"
        )

    def test_current_team_member_can_read_team_messages(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 200)

    def test_removed_team_member_cannot_read_old_team_messages(self):
        TeamMembership.objects.filter(team=self.team, user=self.member).delete()
        self.client.force_authenticate(self.member)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 404)

    def test_removed_team_member_cannot_edit_old_team_messages(self):
        message = self.conversation.messages.first()
        TeamMembership.objects.filter(team=self.team, user=self.member).delete()
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/messages/{message.public_id}/",
            {"body": "Unauthorized edit"}, format="json"
        )
        self.assertEqual(response.status_code, 404)

    def test_removed_team_member_cannot_see_team_conversation_in_list(self):
        TeamMembership.objects.filter(team=self.team, user=self.member).delete()
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/conversations/")
        self.assertEqual(response.status_code, 200)
        returned_ids = [item["public_id"] for item in response.data["results"]]
        self.assertNotIn(str(self.conversation.public_id), returned_ids)



class CommunityGroupHistoryVisibilityTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="history-owner", password="Strong-pass-928!"
        )
        self.member = User.objects.create_user(
            username="history-member", password="Strong-pass-928!"
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه تاریخچه",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation,
            created_by=self.owner,
            is_active=True,
        )
        self.old_message = Message.objects.create(
            conversation=self.conversation,
            sender=self.owner,
            body="پیام قبل از عضویت",
        )
        self.join_url = (
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join/"
        )
        self.settings_url = (
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/history-settings/"
        )
        self.messages_url = (
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )

    def test_new_member_cannot_view_previous_messages_by_default(self):
        self.client.force_authenticate(self.member)
        joined = self.client.post(self.join_url, {}, format="json")
        self.assertEqual(joined.status_code, 200)
        participant = Participant.objects.get(
            conversation=self.conversation, user=self.member
        )
        self.assertFalse(participant.can_view_history)

        history = self.client.get(self.messages_url)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data["results"], [])

    def test_group_owner_can_enable_history_for_future_members(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            self.settings_url,
            {"show_previous_messages_to_new_members": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.group.refresh_from_db()
        self.assertTrue(self.group.show_previous_messages_to_new_members)

        self.client.force_authenticate(self.member)
        joined = self.client.post(self.join_url, {}, format="json")
        self.assertEqual(joined.status_code, 200)
        participant = Participant.objects.get(
            conversation=self.conversation, user=self.member
        )
        self.assertTrue(participant.can_view_history)

        history = self.client.get(self.messages_url)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data["results"]), 1)
        self.assertEqual(history.data["results"][0]["body"], "پیام قبل از عضویت")

    def test_non_owner_cannot_change_group_history_setting(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(
            self.settings_url,
            {"show_previous_messages_to_new_members": True},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.group.refresh_from_db()
        self.assertFalse(self.group.show_previous_messages_to_new_members)



class CommunityGroupManagerTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="group-manager-owner", password="Strong-pass-928!"
        )
        self.manager = User.objects.create_user(
            username="group-manager-member", password="Strong-pass-928!"
        )
        self.nonmember = User.objects.create_user(
            username="group-manager-nonmember", password="Strong-pass-928!"
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه مدیران",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.manager)
        self.base = f"/api/v1/messaging/community/groups/{self.conversation.public_id}/"
        self.managers_url = self.base + "managers/"
        self.members_url = self.base + "members/"
        self.history_url = self.base + "history-settings/"

    def test_only_owner_can_assign_or_revoke_active_member_as_manager(self):
        self.client.force_authenticate(self.owner)
        assigned = self.client.post(
            self.managers_url,
            {"user_public_id": str(self.manager.public_id)},
            format="json",
        )
        self.assertEqual(assigned.status_code, 201)

        roster = self.client.get(self.members_url)
        self.assertEqual(roster.status_code, 200)
        manager_row = next(
            row for row in roster.data
            if row["user_public_id"] == str(self.manager.public_id)
        )
        self.assertTrue(manager_row["is_manager"])

        nonmember_assignment = self.client.post(
            self.managers_url,
            {"user_public_id": str(self.nonmember.public_id)},
            format="json",
        )
        self.assertEqual(nonmember_assignment.status_code, 404)

        self.client.force_authenticate(self.manager)
        cannot_assign = self.client.post(
            self.managers_url,
            {"user_public_id": str(self.nonmember.public_id)},
            format="json",
        )
        self.assertEqual(cannot_assign.status_code, 404)
        self.assertEqual(self.client.get(self.managers_url).status_code, 404)

        history = self.client.patch(
            self.history_url,
            {"show_previous_messages_to_new_members": True},
            format="json",
        )
        self.assertEqual(history.status_code, 200)

        Participant.objects.filter(
            conversation=self.conversation, user=self.manager
        ).update(is_active=False)
        inactive_manager = self.client.patch(
            self.history_url,
            {"show_previous_messages_to_new_members": False},
            format="json",
        )
        self.assertEqual(inactive_manager.status_code, 404)

        self.client.force_authenticate(self.owner)
        revoked = self.client.delete(self.managers_url + str(self.manager.public_id) + "/")
        self.assertEqual(revoked.status_code, 200)

    def test_group_directory_marks_active_managers_without_exposing_owner_identity(self):
        from apps.messaging.models import CommunityGroupManager
        CommunityGroupManager.objects.create(
            group=self.group, user=self.manager, assigned_by=self.owner
        )
        self.client.force_authenticate(self.manager)
        response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(response.status_code, 200)
        item = next(
            row for row in response.data
            if row["public_id"] == str(self.conversation.public_id)
        )
        self.assertTrue(item["can_manage"])
        self.assertFalse(item["is_owner"])
        self.assertNotIn("created_by", item)

        Participant.objects.filter(
            conversation=self.conversation, user=self.manager
        ).update(is_active=False)
        response = self.client.get("/api/v1/messaging/community/groups/")
        item = next(
            row for row in response.data
            if row["public_id"] == str(self.conversation.public_id)
        )
        self.assertFalse(item["can_manage"])
