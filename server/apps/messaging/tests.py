from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import CommunityGroup, CommunityGroupManager, CommunityGroupJoinRequest, CommunityGroupBan, CommunityGroupModerationLog, Conversation, Message, Participant
from apps.notifications.models import Notification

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

    def test_group_directory_marks_manager_without_exposing_owner_identity(self):
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه فهرست",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            description="توضیح گروه",
            is_active=True,
        )
        owner_response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(owner_response.status_code, 200)
        owner_item = next(item for item in owner_response.data if item["public_id"] == str(conversation.public_id))
        self.assertTrue(owner_item["can_manage"])
        self.assertEqual(owner_item["description"], "توضیح گروه")
        self.assertNotIn("created_by", owner_item)

        self.client.force_authenticate(self.member)
        member_response = self.client.get("/api/v1/messaging/community/groups/")
        member_item = next(item for item in member_response.data if item["public_id"] == str(conversation.public_id))
        self.assertFalse(member_item["can_manage"])

    def test_group_join_request_requires_manager_approval(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه نیازمند تأیید",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=conversation, created_by=self.owner,
            is_active=True, requires_approval=True,
        )
        self.client.force_authenticate(self.member)
        submitted = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {"message": "مایلم به این گروه بپیوندم."}, format="json",
        )
        self.assertEqual(submitted.status_code, 202)
        self.assertTrue(submitted.data["request_pending"])
        directory = self.client.get("/api/v1/messaging/community/groups/")
        group_item = next(item for item in directory.data if item["public_id"] == str(conversation.public_id))
        self.assertEqual(group_item["my_membership_status"], "pending")
        self.assertFalse(Participant.objects.filter(
            conversation=conversation, user=self.member, is_active=True
        ).exists())

        request_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/join-requests/"
        self.client.force_authenticate(self.member)
        forbidden = self.client.get(request_url)
        self.assertEqual(forbidden.status_code, 404)

        self.client.force_authenticate(self.owner)
        pending = self.client.get(request_url)
        self.assertEqual(pending.status_code, 200)
        self.assertEqual(len(pending.data), 1)
        request_id = pending.data[0]["public_id"]

        approved = self.client.post(
            request_url + request_id + "/decision/",
            {"action": "approve"}, format="json",
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.data["status"], CommunityGroupJoinRequest.Status.APPROVED)
        self.assertTrue(Participant.objects.filter(
            conversation=conversation, user=self.member, is_active=True
        ).exists())
        directory_after_approval = self.client.get("/api/v1/messaging/community/groups/")
        approved_group_item = next(
            item for item in directory_after_approval.data
            if item["public_id"] == str(conversation.public_id)
        )
        self.assertEqual(approved_group_item["my_membership_status"], "member")
        self.assertTrue(Notification.objects.filter(
            recipient=self.member, target_type="community_group",
            target_id=str(conversation.public_id), title="درخواست عضویت تأیید شد",
        ).exists())

    def test_active_delegated_manager_can_review_but_inactive_manager_cannot(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه مدیر کمکی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=conversation, created_by=self.owner,
            is_active=True, requires_approval=True,
        )
        manager = User.objects.create_user(username="group-review-manager", password="Strong-pass-928!")
        Participant.objects.create(conversation=conversation, user=manager, is_active=True)
        CommunityGroupManager.objects.create(group=group, user=manager, assigned_by=self.owner)

        self.client.force_authenticate(self.member)
        self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {}, format="json",
        )
        queue_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/join-requests/"

        self.client.force_authenticate(manager)
        queue = self.client.get(queue_url)
        self.assertEqual(queue.status_code, 200)
        request_id = queue.data[0]["public_id"]
        reviewed = self.client.post(
            queue_url + request_id + "/decision/",
            {"action": "approve"}, format="json",
        )
        self.assertEqual(reviewed.status_code, 200)
        self.assertTrue(Participant.objects.filter(
            conversation=conversation, user=self.member, is_active=True
        ).exists())

        second = User.objects.create_user(username="group-review-applicant", password="Strong-pass-928!")
        self.client.force_authenticate(second)
        self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {}, format="json",
        )
        manager_participant = Participant.objects.get(conversation=conversation, user=manager)
        manager_participant.is_active = False
        manager_participant.save(update_fields=["is_active"])
        self.client.force_authenticate(manager)
        forbidden = self.client.get(queue_url)
        self.assertEqual(forbidden.status_code, 404)

    def test_group_join_request_can_be_rejected_and_does_not_add_member(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه بررسی درخواست",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        CommunityGroup.objects.create(
            conversation=conversation, created_by=self.owner,
            is_active=True, requires_approval=True,
        )
        self.client.force_authenticate(self.member)
        submitted = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {}, format="json",
        )
        request_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/join-requests/"
        self.client.force_authenticate(self.owner)
        pending = self.client.get(request_url)
        rejected = self.client.post(
            request_url + pending.data[0]["public_id"] + "/decision/",
            {"action": "reject"}, format="json",
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(rejected.data["status"], CommunityGroupJoinRequest.Status.REJECTED)
        self.assertFalse(Participant.objects.filter(
            conversation=conversation, user=self.member, is_active=True
        ).exists())

    def test_manager_can_remove_member_and_owner_can_unban(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه مدیریت اعضا",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=conversation, created_by=self.owner, is_active=True,
        )
        manager = User.objects.create_user(username="moderation-manager", password="Strong-pass-928!")
        target = User.objects.create_user(username="moderation-target", password="Strong-pass-928!")
        Participant.objects.create(conversation=conversation, user=self.owner, is_active=True)
        Participant.objects.create(conversation=conversation, user=manager, is_active=True)
        Participant.objects.create(conversation=conversation, user=target, is_active=True)
        CommunityGroupManager.objects.create(group=group, user=manager, assigned_by=self.owner)
        endpoint = f"/api/v1/messaging/community/groups/{conversation.public_id}/moderation/"

        self.client.force_authenticate(manager)
        removed = self.client.post(endpoint, {
            "user_public_id": str(target.public_id), "action": "remove",
        }, format="json")
        self.assertEqual(removed.status_code, 200)
        target_participant = Participant.objects.get(conversation=conversation, user=target)
        self.assertFalse(target_participant.is_active)
        self.assertFalse(CommunityGroupBan.objects.filter(group=group, user=target, revoked_at__isnull=True).exists())

        target_participant.is_active = True
        target_participant.save(update_fields=["is_active"])
        banned = self.client.post(endpoint, {
            "user_public_id": str(target.public_id), "action": "ban", "reason": "نقض قوانین گروه",
        }, format="json")
        self.assertEqual(banned.status_code, 200)
        self.assertFalse(Participant.objects.get(conversation=conversation, user=target).is_active)
        self.assertTrue(CommunityGroupBan.objects.filter(group=group, user=target, revoked_at__isnull=True).exists())
        self.client.force_authenticate(target)
        blocked_rejoin = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        self.assertEqual(blocked_rejoin.status_code, 404)
        self.assertEqual(CommunityGroupModerationLog.objects.filter(group=group).count(), 2)

        roster = self.client.get(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/members/"
        )
        banned_row = next(row for row in roster.data if row["user_public_id"] == str(target.public_id))
        self.assertTrue(banned_row["is_banned"])
        self.assertFalse(banned_row["is_active"])

        cannot_ban_owner = self.client.post(endpoint, {
            "user_public_id": str(self.owner.public_id), "action": "ban",
        }, format="json")
        self.assertEqual(cannot_ban_owner.status_code, 404)

        self.client.force_authenticate(self.owner)
        unbanned = self.client.post(endpoint, {
            "user_public_id": str(target.public_id), "action": "unban",
        }, format="json")
        self.assertEqual(unbanned.status_code, 200)
        self.assertFalse(CommunityGroupBan.objects.filter(
            group=group, user=target, revoked_at__isnull=True
        ).exists())
        self.assertFalse(Participant.objects.get(conversation=conversation, user=target).is_active)
        self.client.force_authenticate(target)
        allowed_rejoin = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        self.assertEqual(allowed_rejoin.status_code, 200)
        self.assertTrue(Participant.objects.get(conversation=conversation, user=target).is_active)
        self.assertEqual(CommunityGroupModerationLog.objects.filter(group=group).count(), 3)

    def test_inactive_manager_cannot_read_or_perform_moderation(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه مدیر غیرفعال",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(conversation=conversation, created_by=self.owner)
        manager = User.objects.create_user(username="inactive-moderator", password="Strong-pass-928!")
        target = User.objects.create_user(username="inactive-moderation-target", password="Strong-pass-928!")
        Participant.objects.create(conversation=conversation, user=manager, is_active=False)
        Participant.objects.create(conversation=conversation, user=target, is_active=True)
        CommunityGroupManager.objects.create(group=group, user=manager, assigned_by=self.owner)
        self.client.force_authenticate(manager)
        endpoint = f"/api/v1/messaging/community/groups/{conversation.public_id}/moderation/"
        self.assertEqual(self.client.get(endpoint).status_code, 404)
        self.assertEqual(self.client.post(endpoint, {
            "user_public_id": str(target.public_id), "action": "ban",
        }, format="json").status_code, 404)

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
            recipient=recipient,
            actor=self.owner,
            notification_type=Notification.Type.MESSAGE,
            target_type="conversation",
            target_id=str(self.conversation.public_id),
        )
        self.assertEqual(notification.title, "پیام جدید")
        self.assertNotIn("پیام آزمایشی", notification.body)
        self.assertFalse(Notification.objects.filter(recipient=self.owner).exists())
        self.assertFalse(Notification.objects.filter(recipient=inactive).exists())

    def test_non_participant_cannot_trigger_message_notifications(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/",
            {"body": "پیام غیرمجاز"},
            format="json",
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
            sender=self.owner,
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
        recipient = User.objects.create_user(username="unread-recipient", password="Strong-pass-928!")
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

    def test_group_owner_can_assign_and_revoke_an_active_member_as_manager(self):
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه مدیران",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            is_active=True,
        )
        Participant.objects.create(conversation=conversation, user=self.owner, is_active=True)
        Participant.objects.create(conversation=conversation, user=self.other, is_active=True)
        managers_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/managers/"

        assigned = self.client.post(
            managers_url,
            {"user_public_id": str(self.other.public_id)},
            format="json",
        )
        self.assertEqual(assigned.status_code, 201)
        self.assertTrue(CommunityGroupManager.objects.filter(group=group, user=self.other).exists())
        roster = self.client.get(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/members/"
        )
        self.assertEqual(roster.status_code, 200)
        self.assertEqual(len(roster.data), 2)
        self.assertTrue(next(row for row in roster.data if row["user_public_id"] == str(self.other.public_id))["is_manager"])

        self.client.force_authenticate(self.other)
        forbidden_roster = self.client.get(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/members/"
        )
        self.assertEqual(forbidden_roster.status_code, 404)
        listing = self.client.get("/api/v1/messaging/community/groups/")
        item = next(row for row in listing.data if row["public_id"] == str(conversation.public_id))
        self.assertTrue(item["can_manage"])
        self.assertFalse(item["is_owner"])

        history_setting = self.client.patch(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/history-settings/",
            {"show_previous_messages_to_new_members": True},
            format="json",
        )
        self.assertEqual(history_setting.status_code, 200)

        cannot_assign = self.client.post(
            managers_url,
            {"user_public_id": str(self.owner.public_id)},
            format="json",
        )
        self.assertEqual(cannot_assign.status_code, 404)
        cannot_list_managers = self.client.get(managers_url)
        self.assertEqual(cannot_list_managers.status_code, 404)

        self.client.force_authenticate(self.owner)
        revoked = self.client.delete(managers_url + str(self.other.public_id) + "/")
        self.assertEqual(revoked.status_code, 200)
        self.assertFalse(CommunityGroupManager.objects.filter(group=group, user=self.other).exists())

    def test_group_manager_can_enable_history_for_new_members(self):
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه با تاریخچه",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            is_active=True,
        )
        old_message = Message.objects.create(
            conversation=conversation,
            sender=self.owner,
            body="پیام قدیمی گروه",
        )
        setting_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/history-settings/"

        enabled = self.client.patch(
            setting_url,
            {"show_previous_messages_to_new_members": True},
            format="json",
        )
        self.assertEqual(enabled.status_code, 200)
        group.refresh_from_db()
        self.assertTrue(group.show_previous_messages_to_new_members)

        self.client.force_authenticate(self.other)
        forbidden = self.client.patch(
            setting_url,
            {"show_previous_messages_to_new_members": False},
            format="json",
        )
        self.assertEqual(forbidden.status_code, 404)
        group.refresh_from_db()
        self.assertTrue(group.show_previous_messages_to_new_members)

        joined = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {}, format="json",
        )
        self.assertEqual(joined.status_code, 200)
        membership = Participant.objects.get(conversation=conversation, user=self.other)
        self.assertTrue(membership.can_view_history)
        history = self.client.get(
            f"/api/v1/messaging/conversations/{conversation.public_id}/messages/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(
            [item["public_id"] for item in history.data["results"]],
            [str(old_message.public_id)],
        )

    def test_group_manager_can_disable_history_again(self):
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه با تنظیم قابل تغییر",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            show_previous_messages_to_new_members=True,
            is_active=True,
        )
        old_message = Message.objects.create(
            conversation=conversation,
            sender=self.owner,
            body="پیام قدیمی",
        )
        setting_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/history-settings/"
        disabled = self.client.patch(
            setting_url,
            {"show_previous_messages_to_new_members": False},
            format="json",
        )
        self.assertEqual(disabled.status_code, 200)

        self.client.force_authenticate(self.other)
        self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {}, format="json",
        )
        history = self.client.get(
            f"/api/v1/messaging/conversations/{conversation.public_id}/messages/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data["results"], [])

    def test_changing_group_setting_does_not_retroactively_change_existing_members(self):
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه سیاست آینده",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            is_active=True,
        )
        old_message = Message.objects.create(
            conversation=conversation,
            sender=self.owner,
            body="پیام پیش از عضو شدن",
        )
        membership = Participant.objects.create(
            conversation=conversation,
            user=self.other,
            is_active=True,
        )
        self.client.patch(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/history-settings/",
            {"show_previous_messages_to_new_members": True},
            format="json",
        )
        membership.refresh_from_db()
        self.assertFalse(membership.can_view_history)

        self.client.force_authenticate(self.other)
        history = self.client.get(
            f"/api/v1/messaging/conversations/{conversation.public_id}/messages/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data["results"], [])
