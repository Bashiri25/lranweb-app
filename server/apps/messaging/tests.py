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



class CommunityGroupJoinApprovalTests(APITestCase):
    def setUp(self):
        from apps.messaging.models import CommunityGroupJoinRequest, CommunityGroupManager

        self.JoinRequest = CommunityGroupJoinRequest
        self.GroupManager = CommunityGroupManager
        self.owner = User.objects.create_user(
            username="join-approval-owner", password="Strong-pass-928!"
        )
        self.manager = User.objects.create_user(
            username="join-approval-manager", password="Strong-pass-928!"
        )
        self.member = User.objects.create_user(
            username="join-approval-member", password="Strong-pass-928!"
        )
        self.outsider = User.objects.create_user(
            username="join-approval-outsider", password="Strong-pass-928!"
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه نیازمند تأیید",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation,
            created_by=self.owner,
            requires_approval=True,
            show_previous_messages_to_new_members=False,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.manager)
        self.GroupManager.objects.create(
            group=self.group, user=self.manager, assigned_by=self.owner
        )
        self.base = f"/api/v1/messaging/community/groups/{self.conversation.public_id}/"
        self.join_url = self.base + "join/"
        self.requests_url = self.base + "join-requests/"

    def test_request_stays_pending_until_active_manager_approves(self):
        self.client.force_authenticate(self.member)
        first = self.client.post(
            self.join_url, {"message": "مایلم عضو شوم."}, format="json"
        )
        self.assertEqual(first.status_code, 202)
        request_id = first.data["request_id"]
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.member, is_active=True
        ).exists())

        second = self.client.post(
            self.join_url, {"message": "درخواست تکراری"}, format="json"
        )
        self.assertEqual(second.status_code, 202)
        self.assertEqual(second.data["request_id"], request_id)
        self.assertEqual(self.JoinRequest.objects.filter(
            group=self.group, user=self.member, status=self.JoinRequest.Status.PENDING
        ).count(), 1)
        self.assertEqual(Notification.objects.filter(
            target_type="group_join_request", target_id=request_id
        ).count(), 2)

        directory = self.client.get("/api/v1/messaging/community/groups/")
        item = next(row for row in directory.data if row["public_id"] == str(self.conversation.public_id))
        self.assertEqual(item["my_membership_status"], "pending")

        self.client.force_authenticate(self.manager)
        queue = self.client.get(self.requests_url)
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(queue.data[0]["public_id"], request_id)
        decision = self.client.post(
            self.requests_url + request_id + "/decision/",
            {"action": "approve"}, format="json"
        )
        self.assertEqual(decision.status_code, 200)
        participant = Participant.objects.get(
            conversation=self.conversation, user=self.member
        )
        self.assertTrue(participant.is_active)
        self.assertFalse(participant.can_view_history)
        request = self.JoinRequest.objects.get(public_id=request_id)
        self.assertEqual(request.status, self.JoinRequest.Status.APPROVED)
        self.assertTrue(Notification.objects.filter(
            recipient=self.member, target_type="community_group",
            target_id=str(self.conversation.public_id),
            title="درخواست عضویت تأیید شد",
        ).exists())

        self.client.force_authenticate(self.member)
        directory = self.client.get("/api/v1/messaging/community/groups/")
        item = next(row for row in directory.data if row["public_id"] == str(self.conversation.public_id))
        self.assertEqual(item["my_membership_status"], "member")

    def test_rejected_request_does_not_grant_membership_and_can_be_resubmitted(self):
        self.client.force_authenticate(self.member)
        submitted = self.client.post(self.join_url, {}, format="json")
        request_id = submitted.data["request_id"]
        self.client.force_authenticate(self.owner)
        rejected = self.client.post(
            self.requests_url + request_id + "/decision/",
            {"action": "reject"}, format="json"
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.member, is_active=True
        ).exists())
        self.assertEqual(
            self.JoinRequest.objects.get(public_id=request_id).status,
            self.JoinRequest.Status.REJECTED,
        )

        self.client.force_authenticate(self.member)
        resubmitted = self.client.post(self.join_url, {}, format="json")
        self.assertEqual(resubmitted.status_code, 202)
        self.assertNotEqual(resubmitted.data["request_id"], request_id)
        self.assertEqual(self.JoinRequest.objects.filter(
            group=self.group, user=self.member
        ).count(), 2)

    def test_non_manager_cannot_list_or_decide_join_requests(self):
        self.client.force_authenticate(self.member)
        submitted = self.client.post(self.join_url, {}, format="json")
        request_id = submitted.data["request_id"]
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(self.requests_url).status_code, 404)
        denied = self.client.post(
            self.requests_url + request_id + "/decision/",
            {"action": "approve"}, format="json"
        )
        self.assertEqual(denied.status_code, 404)

    def test_group_history_policy_and_join_approval_settings_are_updated_together(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            self.base + "history-settings/",
            {
                "show_previous_messages_to_new_members": True,
                "requires_approval": False,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.group.refresh_from_db()
        self.assertTrue(self.group.show_previous_messages_to_new_members)
        self.assertFalse(self.group.requires_approval)

        self.client.force_authenticate(self.member)
        joined = self.client.post(self.join_url, {}, format="json")
        self.assertEqual(joined.status_code, 200)
        participant = Participant.objects.get(
            conversation=self.conversation, user=self.member
        )
        self.assertTrue(participant.is_active)
        self.assertTrue(participant.can_view_history)



class CommunityGroupModerationTests(APITestCase):
    def setUp(self):
        from apps.messaging.models import CommunityGroupManager

        self.owner = User.objects.create_user(
            username="moderation-owner", password="Strong-pass-928!"
        )
        self.manager = User.objects.create_user(
            username="moderation-manager", password="Strong-pass-928!"
        )
        self.target = User.objects.create_user(
            username="moderation-target", password="Strong-pass-928!"
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه مدیریت اعضا",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.manager)
        Participant.objects.create(conversation=self.conversation, user=self.target)
        CommunityGroupManager.objects.create(
            group=self.group, user=self.manager, assigned_by=self.owner
        )
        self.endpoint = (
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/moderation/"
        )
        self.members_url = (
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/"
        )
        self.join_url = (
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join/"
        )

    def test_manager_can_remove_and_ban_member_owner_can_unban_without_auto_rejoin(self):
        from apps.messaging.models import CommunityGroupBan, CommunityGroupModerationLog

        self.client.force_authenticate(self.manager)
        removed = self.client.post(self.endpoint, {
            "user_public_id": str(self.target.public_id),
            "action": "remove",
            "reason": "غیرفعال بودن طولانی",
        }, format="json")
        self.assertEqual(removed.status_code, 200)
        self.assertFalse(Participant.objects.get(
            conversation=self.conversation, user=self.target
        ).is_active)

        self.client.force_authenticate(self.target)
        self.assertEqual(self.client.post(self.join_url, {}, format="json").status_code, 200)
        self.client.force_authenticate(self.manager)
        banned = self.client.post(self.endpoint, {
            "user_public_id": str(self.target.public_id),
            "action": "ban",
            "reason": "نقض قوانین گروه",
        }, format="json")
        self.assertEqual(banned.status_code, 200)
        self.assertTrue(CommunityGroupBan.objects.filter(
            group=self.group, user=self.target, revoked_at__isnull=True
        ).exists())
        self.assertFalse(Participant.objects.get(
            conversation=self.conversation, user=self.target
        ).is_active)

        self.client.force_authenticate(self.target)
        self.assertEqual(self.client.post(self.join_url, {}, format="json").status_code, 404)
        roster = self.client.get(self.members_url)
        self.assertEqual(roster.status_code, 404)

        self.client.force_authenticate(self.manager)
        logs = self.client.get(self.endpoint)
        self.assertEqual(logs.status_code, 200)
        self.assertEqual(len(logs.data), 2)
        roster = self.client.get(self.members_url)
        self.assertEqual(roster.status_code, 200)
        banned_row = next(
            row for row in roster.data
            if row["user_public_id"] == str(self.target.public_id)
        )
        self.assertTrue(banned_row["is_banned"])
        self.assertFalse(banned_row["is_active"])

        from django.core.exceptions import ValidationError
        from apps.messaging.models import CommunityGroupModerationLog
        log = CommunityGroupModerationLog.objects.filter(group=self.group).first()
        log.reason = "تغییر غیرمجاز"
        with self.assertRaises(ValidationError):
            log.save()
        with self.assertRaises(ValidationError):
            log.delete()

        self.client.force_authenticate(self.owner)
        unbanned = self.client.post(self.endpoint, {
            "user_public_id": str(self.target.public_id), "action": "unban",
        }, format="json")
        self.assertEqual(unbanned.status_code, 200)
        self.assertFalse(CommunityGroupBan.objects.filter(
            group=self.group, user=self.target, revoked_at__isnull=True
        ).exists())
        self.assertFalse(Participant.objects.get(
            conversation=self.conversation, user=self.target
        ).is_active)

        self.client.force_authenticate(self.target)
        self.assertEqual(self.client.post(self.join_url, {}, format="json").status_code, 200)
        self.assertTrue(Participant.objects.get(
            conversation=self.conversation, user=self.target
        ).is_active)
        self.assertEqual(CommunityGroupModerationLog.objects.filter(group=self.group).count(), 3)

    def test_manager_cannot_moderate_owner_or_another_manager(self):
        from apps.messaging.models import CommunityGroupManager

        second_manager = User.objects.create_user(
            username="moderation-second-manager", password="Strong-pass-928!"
        )
        Participant.objects.create(conversation=self.conversation, user=second_manager)
        CommunityGroupManager.objects.create(
            group=self.group, user=second_manager, assigned_by=self.owner
        )
        self.client.force_authenticate(self.manager)
        owner_attempt = self.client.post(self.endpoint, {
            "user_public_id": str(self.owner.public_id), "action": "ban",
        }, format="json")
        second_manager_attempt = self.client.post(self.endpoint, {
            "user_public_id": str(second_manager.public_id), "action": "ban",
        }, format="json")
        self.assertEqual(owner_attempt.status_code, 404)
        self.assertEqual(second_manager_attempt.status_code, 404)

        self.client.force_authenticate(self.owner)
        owner_ban = self.client.post(self.endpoint, {
            "user_public_id": str(second_manager.public_id), "action": "ban",
        }, format="json")
        self.assertEqual(owner_ban.status_code, 200)
        self.assertFalse(CommunityGroupManager.objects.filter(
            group=self.group, user=second_manager
        ).exists())

    def test_banning_pending_applicant_rejects_request_and_blocks_rejoin(self):
        from apps.messaging.models import CommunityGroupBan, CommunityGroupJoinRequest

        self.group.requires_approval = True
        self.group.save(update_fields=["requires_approval"])
        # The fixture normally makes target an active member; this test models
        # a pending applicant, so remove that membership before requesting.
        Participant.objects.filter(
            conversation=self.conversation, user=self.target
        ).delete()
        self.client.force_authenticate(self.target)
        submitted = self.client.post(self.join_url, {}, format="json")
        self.assertEqual(submitted.status_code, 202)
        request_id = submitted.data["request_id"]

        self.client.force_authenticate(self.manager)
        banned = self.client.post(self.endpoint, {
            "user_public_id": str(self.target.public_id), "action": "ban",
        }, format="json")
        self.assertEqual(banned.status_code, 200)
        self.assertEqual(
            CommunityGroupJoinRequest.objects.get(public_id=request_id).status,
            CommunityGroupJoinRequest.Status.REJECTED,
        )
        self.assertTrue(CommunityGroupBan.objects.filter(
            group=self.group, user=self.target, revoked_at__isnull=True
        ).exists())
        self.client.force_authenticate(self.target)
        self.assertEqual(self.client.post(self.join_url, {}, format="json").status_code, 404)

    def test_inactive_manager_cannot_view_or_perform_moderation(self):
        Participant.objects.filter(
            conversation=self.conversation, user=self.manager
        ).update(is_active=False)
        self.client.force_authenticate(self.manager)
        self.assertEqual(self.client.get(self.endpoint).status_code, 404)
        denied = self.client.post(self.endpoint, {
            "user_public_id": str(self.target.public_id), "action": "ban",
        }, format="json")
        self.assertEqual(denied.status_code, 404)



class MessageEditHistoryTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="edit-history-owner", password="Strong-pass-928!"
        )
        self.member = User.objects.create_user(
            username="edit-history-member", password="Strong-pass-928!"
        )
        self.outsider = User.objects.create_user(
            username="edit-history-outsider", password="Strong-pass-928!"
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="تاریخچه ویرایش پیام",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.message = Message.objects.create(
            conversation=self.conversation, sender=self.owner, body="نسخه اول"
        )
        self.detail_url = f"/api/v1/messaging/messages/{self.message.public_id}/"
        self.history_url = self.detail_url + "edit-history/"

    def test_edit_preserves_previous_body_and_history_is_visible_to_members(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.detail_url, {"body": "نسخه دوم"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.message.refresh_from_db()
        self.assertEqual(self.message.body, "نسخه دوم")
        self.assertEqual(self.message.edit_history.count(), 1)
        self.assertEqual(self.message.edit_history.first().previous_body, "نسخه اول")

        self.client.force_authenticate(self.member)
        history = self.client.get(self.history_url)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data), 1)
        self.assertEqual(history.data[0]["previous_body"], "نسخه اول")

    def test_unchanged_message_does_not_create_history_entry(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            self.detail_url, {"body": "نسخه اول"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.message.edit_history.count(), 0)

    def test_non_member_cannot_read_message_edit_history(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.history_url)
        self.assertEqual(response.status_code, 404)

    def test_edit_history_is_append_only(self):
        from django.core.exceptions import ValidationError
        from apps.messaging.models import MessageEdit

        entry = MessageEdit.objects.create(
            message=self.message, editor=self.owner, previous_body="نسخه پیشین"
        )
        entry.previous_body = "دستکاری"
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            entry.delete()
