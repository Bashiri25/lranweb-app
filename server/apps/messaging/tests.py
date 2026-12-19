from datetime import timedelta
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from django.utils import timezone

from .models import CommunityGroup, CommunityGroupInvite, Conversation, Message, MessageAttachment, MessagePin, MessageReaction, Participant, MessageReport
from apps.documents.models import SecureDocument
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
        self.assertEqual(Participant.objects.get(conversation=group.conversation, user=self.owner).role, Participant.Role.ADMIN)

    def test_direct_join_does_not_reveal_whether_group_exists(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه عمومی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        CommunityGroup.objects.create(conversation=conversation, created_by=self.owner)
        self.client.force_authenticate(self.member)
        existing = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        missing = self.client.post(
            "/api/v1/messaging/community/groups/00000000-0000-0000-0000-000000000001/join/", {}, format="json"
        )
        self.assertEqual(existing.status_code, 404)
        self.assertEqual(missing.status_code, 404)
        self.assertFalse(Participant.objects.filter(conversation=conversation, user=self.member).exists())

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

    def test_non_member_cannot_reactivate_old_membership_by_guessing_group_id(self):
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه بازگشت عضو",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        CommunityGroup.objects.create(conversation=conversation, created_by=self.owner)
        Participant.objects.create(
            conversation=conversation,
            user=self.member,
            role=Participant.Role.MODERATOR,
            is_active=False,
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        participant = Participant.objects.get(conversation=conversation, user=self.member)
        self.assertFalse(participant.is_active)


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


class ConversationCreationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="conversation-owner", password="Strong-pass-928!")
        self.first = User.objects.create_user(username="conversation-first", password="Strong-pass-928!")
        self.second = User.objects.create_user(username="conversation-second", password="Strong-pass-928!")
        self.client.force_authenticate(self.owner)

    def test_one_other_participant_creates_private_conversation(self):
        response = self.client.post("/api/v1/messaging/conversations/", {
            "participant_ids": [str(self.first.public_id)],
            "title": "گفتگوی خصوصی",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        conversation = Conversation.objects.get(public_id=response.data["public_id"])
        self.assertEqual(conversation.conversation_type, Conversation.ConversationType.PRIVATE)

    def test_multiple_other_participants_create_group_conversation(self):
        response = self.client.post("/api/v1/messaging/conversations/", {
            "participant_ids": [str(self.first.public_id), str(self.second.public_id)],
            "title": "گفتگوی چندنفره",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        conversation = Conversation.objects.get(public_id=response.data["public_id"])
        self.assertEqual(conversation.conversation_type, Conversation.ConversationType.GROUP)
        self.assertEqual(conversation.participants.count(), 3)

    def test_duplicate_participant_ids_are_rejected(self):
        public_id = str(self.first.public_id)
        response = self.client.post("/api/v1/messaging/conversations/", {
            "participant_ids": [public_id, public_id],
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Conversation.objects.exists())


class CommunityGroupModerationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="moderation-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="moderation-member", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه مدیریت",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=conversation, created_by=self.owner, group_type="topic"
        )
        Participant.objects.create(
            conversation=conversation, user=self.owner, role=Participant.Role.ADMIN
        )
        Participant.objects.create(conversation=conversation, user=self.member)

    def test_group_admin_can_promote_member_to_moderator(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/members/{self.member.public_id}/role/",
            {"role": "moderator"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.member.refresh_from_db()
        self.assertEqual(
            Participant.objects.get(conversation=self.group.conversation, user=self.member).role,
            Participant.Role.MODERATOR
        )

    def test_regular_member_cannot_change_roles(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/members/{self.owner.public_id}/role/",
            {"role": "moderator"}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    def test_creator_cannot_be_removed_by_moderator(self):
        self.client.force_authenticate(self.owner)
        response = self.client.delete(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/members/{self.owner.public_id}/"
        )
        self.assertEqual(response.status_code, 403)


class MessageReportTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="report-sender", password="Strong-pass-928!")
        self.reporter = User.objects.create_user(username="report-user", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="report-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender, title="گفتگو برای گزارش",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.reporter)
        self.message = Message.objects.create(conversation=self.conversation, sender=self.sender, body="پیام نمونه")
    def test_participant_can_report_message(self):
        self.client.force_authenticate(self.reporter)
        response = self.client.post(f"/api/v1/messaging/messages/{self.message.public_id}/report/", {"reason": "spam"}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(MessageReport.objects.count(), 1)
    def test_duplicate_report_does_not_create_second_record(self):
        self.client.force_authenticate(self.reporter)
        url = f"/api/v1/messaging/messages/{self.message.public_id}/report/"
        self.client.post(url, {"reason": "spam"}, format="json")
        response = self.client.post(url, {"reason": "scam"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(MessageReport.objects.count(), 1)
    def test_non_participant_cannot_report_message(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(f"/api/v1/messaging/messages/{self.message.public_id}/report/", {"reason": "spam"}, format="json")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(MessageReport.objects.count(), 0)
    def test_sender_cannot_report_own_message(self):
        self.client.force_authenticate(self.sender)
        response = self.client.post(f"/api/v1/messaging/messages/{self.message.public_id}/report/", {"reason": "spam"}, format="json")
        self.assertEqual(response.status_code, 400)


class MessageReportModerationTests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username="report-staff", password="Strong-pass-928!", is_staff=True)
        self.sender = User.objects.create_user(username="review-sender", password="Strong-pass-928!")
        self.reporter = User.objects.create_user(username="review-reporter", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.sender, title="گفتگو",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=conversation, user=self.sender)
        Participant.objects.create(conversation=conversation, user=self.reporter)
        message = Message.objects.create(conversation=conversation, sender=self.sender, body="متن گزارش‌شده")
        self.report = MessageReport.objects.create(
            message=message, reporter=self.reporter, reason=MessageReport.Reason.SPAM
        )

    def test_staff_can_review_report_and_record_reviewer(self):
        self.client.force_authenticate(self.staff)
        response = self.client.patch(
            f"/api/v1/messaging/moderation/message-reports/{self.report.pk}/",
            {"status": "actioned"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, MessageReport.Status.ACTIONED)
        self.assertEqual(self.report.reviewed_by, self.staff)
        self.assertIsNotNone(self.report.reviewed_at)

    def test_non_staff_cannot_list_reports(self):
        self.client.force_authenticate(self.reporter)
        response = self.client.get("/api/v1/messaging/moderation/message-reports/")
        self.assertEqual(response.status_code, 403)

    def test_staff_can_list_pending_reports(self):
        self.client.force_authenticate(self.staff)
        response = self.client.get("/api/v1/messaging/moderation/message-reports/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)


class MessageSendThrottleTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="throttle-sender", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="محدودیت ارسال",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        self.client.force_authenticate(self.sender)
        self.url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"

    def test_sender_is_limited_to_ten_messages_per_minute(self):
        for index in range(10):
            response = self.client.post(self.url, {"body": f"پیام آزمایشی {index}"}, format="json")
            self.assertEqual(response.status_code, 201)
        blocked = self.client.post(self.url, {"body": "پیام یازدهم"}, format="json")
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(Message.objects.filter(sender=self.sender).count(), 10)

    def test_reading_messages_is_not_limited_by_send_throttle(self):
        for index in range(10):
            Message.objects.create(
                conversation=self.conversation,
                sender=self.sender,
                body=f"پیام قبلی {index}",
            )
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)


class CommunityGroupOwnershipTransferTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="transfer-owner", password="Strong-pass-928!")
        self.new_owner = User.objects.create_user(username="transfer-new-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="transfer-member", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه انتقال مدیریت",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            group_type=CommunityGroup.GroupType.TOPIC,
        )
        Participant.objects.create(
            conversation=conversation, user=self.owner, role=Participant.Role.ADMIN
        )
        Participant.objects.create(conversation=conversation, user=self.new_owner)
        Participant.objects.create(conversation=conversation, user=self.member)

    def test_owner_can_transfer_management_to_active_member(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/transfer-ownership/",
            {"user_id": str(self.new_owner.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.group.refresh_from_db()
        old_owner = Participant.objects.get(conversation=self.group.conversation, user=self.owner)
        new_owner = Participant.objects.get(conversation=self.group.conversation, user=self.new_owner)
        self.assertEqual(self.group.created_by, self.new_owner)
        self.assertEqual(old_owner.role, Participant.Role.MEMBER)
        self.assertEqual(new_owner.role, Participant.Role.ADMIN)

    def test_regular_member_cannot_transfer_management(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/transfer-ownership/",
            {"user_id": str(self.new_owner.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.group.refresh_from_db()
        self.assertEqual(self.group.created_by, self.owner)

    def test_old_owner_can_leave_after_transfer(self):
        self.client.force_authenticate(self.owner)
        self.client.post(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/transfer-ownership/",
            {"user_id": str(self.new_owner.public_id)},
            format="json",
        )
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/leave/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Participant.objects.get(conversation=self.group.conversation, user=self.owner).is_active)


class PrivateCommunityGroupInviteTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="private-group-owner", password="Strong-pass-928!")
        self.first = User.objects.create_user(username="private-group-first", password="Strong-pass-928!")
        self.second = User.objects.create_user(username="private-group-second", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه خصوصی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            group_type=CommunityGroup.GroupType.TOPIC,
            is_private=True,
        )
        Participant.objects.create(conversation=conversation, user=self.owner, role=Participant.Role.ADMIN)
        self.invite_create_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/invites/"

    def test_private_group_is_not_listed_or_open_joinable(self):
        self.client.force_authenticate(self.first)
        listing = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(listing.status_code, 200)
        self.assertNotIn(str(self.group.conversation.public_id), [g["public_id"] for g in listing.data])
        join = self.client.post(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/join/",
            {},
            format="json",
        )
        self.assertEqual(join.status_code, 404)
        self.assertFalse(Participant.objects.filter(conversation=self.group.conversation, user=self.first).exists())

    def test_api_can_create_private_group(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/v1/messaging/community/groups/create/",
            {
                "title": "گروه دعوتی",
                "description": "فقط با دعوت",
                "group_type": "topic",
                "is_private": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["is_private"])
        group = CommunityGroup.objects.get(conversation__public_id=response.data["public_id"])
        self.assertTrue(group.is_private)

    def test_owner_can_create_invite_and_member_can_join(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.invite_create_url, {"max_uses": 2}, format="json")
        self.assertEqual(created.status_code, 201)
        token = created.data["token"]
        invite = CommunityGroupInvite.objects.get(group=self.group)
        self.assertNotEqual(invite.token_hash, token)
        self.assertEqual(len(invite.token_hash), 64)

        self.client.force_authenticate(self.first)
        joined = self.client.post(
            "/api/v1/messaging/community/invites/join/",
            {"token": token},
            format="json",
        )
        self.assertEqual(joined.status_code, 200)
        self.assertTrue(Participant.objects.get(conversation=self.group.conversation, user=self.first).is_active)
        invite.refresh_from_db()
        self.assertEqual(invite.use_count, 1)

    def test_invite_use_limit_is_enforced(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.invite_create_url, {"max_uses": 1}, format="json")
        token = created.data["token"]

        self.client.force_authenticate(self.first)
        first_join = self.client.post("/api/v1/messaging/community/invites/join/", {"token": token}, format="json")
        self.assertEqual(first_join.status_code, 200)

        self.client.force_authenticate(self.second)
        second_join = self.client.post("/api/v1/messaging/community/invites/join/", {"token": token}, format="json")
        self.assertEqual(second_join.status_code, 400)
        self.assertFalse(Participant.objects.filter(conversation=self.group.conversation, user=self.second).exists())

    def test_non_admin_cannot_create_invite(self):
        Participant.objects.create(conversation=self.group.conversation, user=self.first)
        self.client.force_authenticate(self.first)
        response = self.client.post(self.invite_create_url, {}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_revoked_invite_cannot_be_used(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.invite_create_url, {}, format="json")
        invite = CommunityGroupInvite.objects.get(group=self.group)
        revoked = self.client.post(
            f"/api/v1/messaging/community/groups/{self.group.conversation.public_id}/invites/{invite.pk}/revoke/",
            {},
            format="json",
        )
        self.assertEqual(revoked.status_code, 200)

        self.client.force_authenticate(self.first)
        joined = self.client.post(
            "/api/v1/messaging/community/invites/join/",
            {"token": created.data["token"]},
            format="json",
        )
        self.assertEqual(joined.status_code, 400)
        self.assertFalse(Participant.objects.filter(conversation=self.group.conversation, user=self.first).exists())

    def test_expired_invite_cannot_be_used(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(self.invite_create_url, {}, format="json")
        invite = CommunityGroupInvite.objects.get(group=self.group)
        from django.utils import timezone
        from datetime import timedelta
        invite.expires_at = timezone.now() - timedelta(seconds=1)
        invite.save(update_fields=["expires_at"])

        self.client.force_authenticate(self.first)
        joined = self.client.post(
            "/api/v1/messaging/community/invites/join/",
            {"token": created.data["token"]},
            format="json",
        )
        self.assertEqual(joined.status_code, 400)


class ConversationUnreadCountTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="unread-owner", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="unread-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گفتگوی شمارنده خوانده‌نشده",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        self.owner_participant = Participant.objects.create(
            conversation=self.conversation,
            user=self.owner,
        )
        Participant.objects.create(conversation=self.conversation, user=self.other)

    def test_unread_count_excludes_own_messages_and_respects_read_marker(self):
        first_received = Message.objects.create(
            conversation=self.conversation,
            sender=self.other,
            body="پیام اول",
        )
        self.owner_participant.last_read_at = first_received.created_at
        self.owner_participant.save(update_fields=["last_read_at"])
        Message.objects.create(
            conversation=self.conversation,
            sender=self.owner,
            body="پیام خودم",
        )
        Message.objects.create(
            conversation=self.conversation,
            sender=self.other,
            body="پیام جدید",
        )

        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/messaging/conversations/")
        self.assertEqual(response.status_code, 200)
        result = next(
            item for item in response.data["results"]
            if item["public_id"] == str(self.conversation.public_id)
        )
        self.assertEqual(result["unread_count"], 1)

    def test_marking_conversation_read_resets_unread_count(self):
        Message.objects.create(
            conversation=self.conversation,
            sender=self.other,
            body="پیام خوانده‌نشده",
        )
        self.client.force_authenticate(self.owner)
        read = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/read/",
            {},
            format="json",
        )
        self.assertEqual(read.status_code, 200)
        response = self.client.get("/api/v1/messaging/conversations/")
        result = next(
            item for item in response.data["results"]
            if item["public_id"] == str(self.conversation.public_id)
        )
        self.assertEqual(result["unread_count"], 0)





class MessageReactionTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="reaction-sender", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="reaction-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="reaction-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی واکنش",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="پیام برای واکنش",
        )
        self.url = f"/api/v1/messaging/messages/{self.message.public_id}/reactions/"

    def test_participant_can_add_reaction_and_see_aggregate(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, {"emoji": "👍"}, format="json")
        self.assertEqual(response.status_code, 201)
        listing = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        reaction = listing.data["results"][0]["reactions"][0]
        self.assertEqual(reaction["emoji"], "👍")
        self.assertEqual(reaction["count"], 1)
        self.assertTrue(reaction["reacted_by_me"])

    def test_duplicate_reaction_is_idempotent(self):
        self.client.force_authenticate(self.member)
        first = self.client.post(self.url, {"emoji": "❤️"}, format="json")
        second = self.client.post(self.url, {"emoji": "❤️"}, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(MessageReaction.objects.filter(message=self.message).count(), 1)

    def test_non_participant_cannot_react(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.post(self.url, {"emoji": "👍"}, format="json")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(MessageReaction.objects.count(), 0)

    def test_user_can_remove_only_their_own_reaction(self):
        MessageReaction.objects.create(
            message=self.message,
            user=self.sender,
            emoji=MessageReaction.Emoji.LIKE,
        )
        self.client.force_authenticate(self.member)
        response = self.client.delete(self.url, {"emoji": "👍"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["removed"])
        self.assertEqual(MessageReaction.objects.count(), 1)

        self.client.force_authenticate(self.sender)
        response = self.client.delete(self.url, {"emoji": "👍"}, format="json")
        self.assertTrue(response.data["removed"])
        self.assertEqual(MessageReaction.objects.count(), 0)

    def test_unsupported_emoji_is_rejected(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, {"emoji": "not-an-emoji"}, format="json")
        self.assertEqual(response.status_code, 400)


class MessageReplyTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="reply-sender", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="reply-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="reply-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی پاسخ",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.original = Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="پیام اصلی برای پاسخ",
        )
        self.url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"

    def test_member_can_reply_to_message_in_same_conversation(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            self.url,
            {"body": "پاسخ به پیام", "reply_to_id": str(self.original.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["reply_to_public_id"], str(self.original.public_id))
        self.assertEqual(response.data["reply_to_preview"]["body"], "پیام اصلی برای پاسخ")

    def test_reply_to_message_in_other_conversation_is_rejected(self):
        other_conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی دوم",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        other_message = Message.objects.create(
            conversation=other_conversation,
            sender=self.sender,
            body="پیام خارج از گفتگو",
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(
            self.url,
            {"body": "پاسخ نامعتبر", "reply_to_id": str(other_message.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Message.objects.filter(conversation=self.conversation).count(), 1)

    def test_reply_to_deleted_message_is_rejected(self):
        from django.utils import timezone
        self.original.deleted_at = timezone.now()
        self.original.save(update_fields=["deleted_at"])
        self.client.force_authenticate(self.member)
        response = self.client.post(
            self.url,
            {"body": "پاسخ به پیام حذف‌شده", "reply_to_id": str(self.original.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


    def test_existing_reply_hides_original_text_after_soft_delete(self):
        self.client.force_authenticate(self.member)
        created = self.client.post(
            self.url,
            {"body": "پاسخ محفوظ", "reply_to_id": str(self.original.public_id)},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.original.deleted_at = timezone.now()
        self.original.save(update_fields=["deleted_at"])
        listing = self.client.get(self.url)
        reply = next(
            item for item in listing.data["results"]
            if item["public_id"] == created.data["public_id"]
        )
        self.assertTrue(reply["reply_to_preview"]["deleted"])
        self.assertIsNone(reply["reply_to_preview"]["body"])

class MessageAttachmentTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="attachment-sender", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="attachment-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="attachment-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی پیوست",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="فایل پیوست را ببین",
        )
        self.document = SecureDocument.objects.create(
            owner=self.sender,
            title="سند خصوصی",
            classification=SecureDocument.Classification.LIMITED,
        )
        self.document.file.name = "secure-documents/test/secret.txt"
        self.document.save(update_fields=["file"])
        self.attach_url = f"/api/v1/messaging/messages/{self.message.public_id}/attachments/"
        self.download_url = (
            f"/api/v1/messaging/messages/{self.message.public_id}/"
            f"attachments/{self.document.public_id}/download/"
        )

    def test_message_sender_can_attach_owned_secure_document(self):
        self.client.force_authenticate(self.sender)
        response = self.client.post(
            self.attach_url,
            {"document_id": str(self.document.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(MessageAttachment.objects.filter(message=self.message, document=self.document).exists())
        listing = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(listing.data["results"][0]["attachments"][0]["document_id"], str(self.document.public_id))

    def test_conversation_member_can_download_attached_document(self):
        MessageAttachment.objects.create(
            message=self.message,
            document=self.document,
            attached_by=self.sender,
        )
        self.client.force_authenticate(self.member)
        with patch("django.db.models.fields.files.FieldFile.open", return_value=BytesIO(b"private file")):
            response = self.client.get(self.download_url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b"".join(response.streaming_content), b"private file")
            self.assertEqual(response["Cache-Control"], "private, no-store")

    def test_outsider_cannot_download_message_attachment(self):
        MessageAttachment.objects.create(
            message=self.message,
            document=self.document,
            attached_by=self.sender,
        )
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.download_url)
        self.assertEqual(response.status_code, 404)

    def test_non_sender_cannot_attach_document_to_another_message(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            self.attach_url,
            {"document_id": str(self.document.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_user_cannot_attach_someone_elses_document(self):
        document_owner = User.objects.create_user(username="another-document-owner", password="Strong-pass-928!")
        other_document = SecureDocument.objects.create(owner=document_owner, title="سند دیگر")
        other_document.file.name = "secure-documents/test/other.txt"
        other_document.save(update_fields=["file"])
        self.client.force_authenticate(self.sender)
        response = self.client.post(
            self.attach_url,
            {"document_id": str(other_document.public_id)},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_sender_can_detach_document_from_message(self):
        attachment = MessageAttachment.objects.create(
            message=self.message,
            document=self.document,
            attached_by=self.sender,
        )
        self.client.force_authenticate(self.sender)
        response = self.client.delete(
            f"/api/v1/messaging/messages/{self.message.public_id}/"
            f"attachments/{self.document.public_id}/",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["removed"])
        self.assertFalse(MessageAttachment.objects.filter(pk=attachment.pk).exists())



class MessageNotificationTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="notification-sender", password="Strong-pass-928!")
        self.active_member = User.objects.create_user(username="notification-member", password="Strong-pass-928!")
        self.inactive_member = User.objects.create_user(username="notification-inactive", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی اعلان",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.active_member)
        Participant.objects.create(
            conversation=self.conversation,
            user=self.inactive_member,
            is_active=False,
        )
        self.client.force_authenticate(self.sender)

    def test_new_message_notifies_only_other_active_members(self):
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/",
            {"body": "این متن محرمانه نباید در اعلان بیاید"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        notifications = Notification.objects.all()
        self.assertEqual(notifications.count(), 1)
        notification = notifications.get()
        self.assertEqual(notification.recipient, self.active_member)
        self.assertEqual(notification.actor, self.sender)
        self.assertEqual(notification.notification_type, Notification.Type.MESSAGE)
        self.assertEqual(notification.target_type, "conversation")
        self.assertEqual(notification.target_id, str(self.conversation.public_id))
        self.assertNotIn("محرمانه", notification.body)
        self.assertFalse(Notification.objects.filter(recipient=self.sender).exists())
        self.assertFalse(Notification.objects.filter(recipient=self.inactive_member).exists())


class ConversationNotificationSettingsTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="mute-sender", password="Strong-pass-928!")
        self.recipient = User.objects.create_user(username="mute-recipient", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="mute-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی اعلان‌ها",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        self.recipient_participant = Participant.objects.create(
            conversation=self.conversation,
            user=self.recipient,
        )
        self.settings_url = (
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/notification-settings/"
        )
        self.message_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"

    def test_user_can_mute_conversation_indefinitely(self):
        self.client.force_authenticate(self.recipient)
        response = self.client.patch(self.settings_url, {"muted": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["muted"])
        self.recipient_participant.refresh_from_db()
        self.assertTrue(self.recipient_participant.is_muted)
        self.assertIsNone(self.recipient_participant.muted_until)

    def test_muted_member_still_receives_messages_but_not_message_notifications(self):
        self.client.force_authenticate(self.recipient)
        mute = self.client.patch(self.settings_url, {"muted": True}, format="json")
        self.assertEqual(mute.status_code, 200)

        self.client.force_authenticate(self.sender)
        sent = self.client.post(self.message_url, {"body": "پیام برای عضو بی‌صدا"}, format="json")
        self.assertEqual(sent.status_code, 201)
        self.assertTrue(Message.objects.filter(conversation=self.conversation).exists())
        self.assertFalse(Notification.objects.filter(recipient=self.recipient).exists())

    def test_unmuting_restores_message_notifications(self):
        self.recipient_participant.is_muted = True
        self.recipient_participant.save(update_fields=["is_muted"])
        self.client.force_authenticate(self.recipient)
        response = self.client.patch(self.settings_url, {"muted": False}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["muted"])

        self.client.force_authenticate(self.sender)
        sent = self.client.post(self.message_url, {"body": "پیام پس از لغو بی‌صدا"}, format="json")
        self.assertEqual(sent.status_code, 201)
        self.assertTrue(Notification.objects.filter(recipient=self.recipient).exists())

    def test_non_participant_cannot_change_notification_settings(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.patch(self.settings_url, {"muted": True}, format="json")
        self.assertEqual(response.status_code, 404)

    def test_timed_mute_expires_automatically(self):
        self.recipient_participant.is_muted = True
        self.recipient_participant.muted_until = timezone.now() - timedelta(seconds=1)
        self.recipient_participant.save(update_fields=["is_muted", "muted_until"])
        self.client.force_authenticate(self.sender)
        sent = self.client.post(self.message_url, {"body": "پیام پس از پایان سکوت"}, format="json")
        self.assertEqual(sent.status_code, 201)
        self.assertTrue(Notification.objects.filter(recipient=self.recipient).exists())

    def test_invalid_mute_expiry_is_rejected(self):
        self.client.force_authenticate(self.recipient)
        response = self.client.patch(
            self.settings_url,
            {"muted": True, "muted_until": "2020-01-01T00:00:00Z"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class ConversationPresenceTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="presence-sender", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="presence-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="presence-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی وضعیت حضور",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        self.sender_participant = Participant.objects.create(
            conversation=self.conversation,
            user=self.sender,
        )
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.presence_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/presence/"
        self.heartbeat_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/heartbeat/"
        self.typing_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/typing/"

    def test_heartbeat_marks_participant_online(self):
        self.client.force_authenticate(self.sender)
        response = self.client.post(self.heartbeat_url, {}, format="json")
        self.assertEqual(response.status_code, 200)
        presence = self.client.get(self.presence_url)
        self.assertEqual(presence.status_code, 200)
        online_ids = [item["user_id"] for item in presence.data["online_users"]]
        self.assertIn(str(self.sender.public_id), online_ids)

    def test_typing_indicator_can_be_started_and_stopped(self):
        self.client.force_authenticate(self.sender)
        started = self.client.post(self.typing_url, {"is_typing": True}, format="json")
        self.assertEqual(started.status_code, 200)
        presence = self.client.get(self.presence_url)
        typing_ids = [item["user_id"] for item in presence.data["typing_users"]]
        self.assertIn(str(self.sender.public_id), typing_ids)

        stopped = self.client.post(self.typing_url, {"is_typing": False}, format="json")
        self.assertEqual(stopped.status_code, 200)
        presence = self.client.get(self.presence_url)
        typing_ids = [item["user_id"] for item in presence.data["typing_users"]]
        self.assertNotIn(str(self.sender.public_id), typing_ids)

    def test_presence_hides_expired_activity_and_typing(self):
        old = timezone.now() - timedelta(minutes=5)
        self.sender_participant.last_active_at = old
        self.sender_participant.typing_until = timezone.now() - timedelta(seconds=1)
        self.sender_participant.save(update_fields=["last_active_at", "typing_until"])
        self.client.force_authenticate(self.member)
        response = self.client.get(self.presence_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["online_users"], [])
        self.assertEqual(response.data["typing_users"], [])

    def test_outsider_cannot_read_or_update_presence(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.presence_url)
        self.assertEqual(response.status_code, 404)
        response = self.client.post(self.heartbeat_url, {}, format="json")
        self.assertEqual(response.status_code, 404)
        response = self.client.post(self.typing_url, {"is_typing": True}, format="json")
        self.assertEqual(response.status_code, 404)

    def test_invalid_typing_payload_is_rejected(self):
        self.client.force_authenticate(self.sender)
        response = self.client.post(self.typing_url, {"is_typing": "yes"}, format="json")
        self.assertEqual(response.status_code, 400)


class CommunityGroupSettingsTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="settings-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="settings-member", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه تنظیمات",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            group_type=CommunityGroup.GroupType.TOPIC,
        )
        Participant.objects.create(
            conversation=conversation,
            user=self.owner,
            role=Participant.Role.ADMIN,
        )
        Participant.objects.create(
            conversation=conversation,
            user=self.member,
            role=Participant.Role.MEMBER,
        )
        self.url = f"/api/v1/messaging/community/groups/{conversation.public_id}/settings/"

    def test_owner_can_update_group_settings(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            self.url,
            {
                "title": "گروه جدید",
                "description": "توضیحات به‌روز",
                "group_type": "professional",
                "city": "کرج",
                "is_private": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.group.refresh_from_db()
        self.group.conversation.refresh_from_db()
        self.assertEqual(self.group.conversation.title, "گروه جدید")
        self.assertEqual(self.group.description, "توضیحات به‌روز")
        self.assertEqual(self.group.group_type, "professional")
        self.assertEqual(self.group.city, "کرج")
        self.assertTrue(self.group.is_private)

    def test_regular_member_cannot_update_group_settings(self):
        self.client.force_authenticate(self.member)
        response = self.client.patch(self.url, {"title": "تغییر غیرمجاز"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_invalid_group_settings_are_rejected(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            self.url,
            {"group_type": "not-a-group-type"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.group.refresh_from_db()
        self.assertEqual(self.group.group_type, CommunityGroup.GroupType.TOPIC)

    def test_unknown_settings_fields_are_rejected(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.url, {"is_active": False}, format="json")
        self.assertEqual(response.status_code, 400)


class MessagePinTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="pin-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="pin-member", password="Strong-pass-928!")
        self.moderator = User.objects.create_user(username="pin-moderator", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه پیام‌های مهم",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation,
            created_by=self.owner,
            group_type=CommunityGroup.GroupType.TOPIC,
        )
        Participant.objects.create(
            conversation=self.conversation,
            user=self.owner,
            role=Participant.Role.ADMIN,
        )
        Participant.objects.create(
            conversation=self.conversation,
            user=self.member,
            role=Participant.Role.MEMBER,
        )
        Participant.objects.create(
            conversation=self.conversation,
            user=self.moderator,
            role=Participant.Role.MODERATOR,
        )
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.owner,
            body="پیام مهم گروه",
        )
        self.pin_url = f"/api/v1/messaging/messages/{self.message.public_id}/pin/"
        self.list_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/pinned-messages/"

    def test_group_moderator_can_pin_message(self):
        self.client.force_authenticate(self.moderator)
        response = self.client.post(self.pin_url, {}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(MessagePin.objects.filter(message=self.message).exists())

    def test_regular_group_member_cannot_pin_message(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(self.pin_url, {}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_member_can_list_pinned_messages(self):
        MessagePin.objects.create(message=self.message, pinned_by=self.owner)
        self.client.force_authenticate(self.member)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["message"]["public_id"], str(self.message.public_id))

    def test_pinning_is_idempotent_and_can_be_removed(self):
        self.client.force_authenticate(self.owner)
        first = self.client.post(self.pin_url, {}, format="json")
        second = self.client.post(self.pin_url, {}, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        removed = self.client.delete(self.pin_url)
        self.assertEqual(removed.status_code, 200)
        self.assertFalse(MessagePin.objects.filter(message=self.message).exists())

    def test_deleted_message_is_removed_from_pinned_list(self):
        MessagePin.objects.create(message=self.message, pinned_by=self.owner)
        self.client.force_authenticate(self.owner)
        deleted = self.client.delete(
            f"/api/v1/messaging/messages/{self.message.public_id}/"
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(MessagePin.objects.filter(message=self.message).exists())

        self.client.force_authenticate(self.member)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])


    def test_conversation_cannot_have_more_than_ten_pins(self):
        pins = [MessagePin.objects.create(message=self.message, pinned_by=self.owner)]
        for index in range(9):
            message = Message.objects.create(
                conversation=self.conversation,
                sender=self.owner,
                body=f"پیام سنجاق‌شده {index}",
            )
            pins.append(MessagePin.objects.create(message=message, pinned_by=self.owner))

        extra = Message.objects.create(
            conversation=self.conversation,
            sender=self.owner,
            body="پیام یازدهم",
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/messages/{extra.public_id}/pin/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(MessagePin.objects.filter(message__conversation=self.conversation).count(), 10)


class MessageSearchTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="search-sender", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="search-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="search-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی جست‌وجو",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.first = Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="آموزش پایتون برای مبتدیان",
        )
        Message.objects.create(
            conversation=self.conversation,
            sender=self.member,
            body="تمرین پایتون و برنامه‌نویسی",
        )
        self.deleted = Message.objects.create(
            conversation=self.conversation,
            sender=self.member,
            body="پیام حذف‌شده درباره پایتون",
        )
        self.deleted.deleted_at = timezone.now()
        self.deleted.save(update_fields=["deleted_at"])
        self.other_conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی دیگر",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Message.objects.create(
            conversation=self.other_conversation,
            sender=self.sender,
            body="پایتون در گفتگوی دیگر",
        )
        self.url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/search/"

    def test_member_can_search_only_visible_messages_in_conversation(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url, {"q": "پایتون"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        returned_ids = {item["public_id"] for item in response.data["results"]}
        self.assertIn(str(self.first.public_id), returned_ids)
        self.assertNotIn(str(self.deleted.public_id), returned_ids)
        self.assertEqual(len(returned_ids), 2)

    def test_non_participant_cannot_search_conversation(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url, {"q": "پایتون"})
        self.assertEqual(response.status_code, 404)

    def test_search_query_length_is_validated(self):
        self.client.force_authenticate(self.member)
        too_short = self.client.get(self.url, {"q": "پ"})
        too_long = self.client.get(self.url, {"q": "پ" * 101})
        self.assertEqual(too_short.status_code, 400)
        self.assertEqual(too_long.status_code, 400)


class MessageReadReceiptsTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="receipt-sender", password="Strong-pass-928!")
        self.reader = User.objects.create_user(username="receipt-reader", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="receipt-other", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="receipt-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی رسید خواندن",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        self.reader_participant = Participant.objects.create(conversation=self.conversation, user=self.reader)
        Participant.objects.create(conversation=self.conversation, user=self.other)
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="پیام آزمایشی",
        )
        self.url = f"/api/v1/messaging/messages/{self.message.public_id}/read-receipts/"

    def test_member_can_see_only_members_who_read_message(self):
        self.reader_participant.last_read_at = self.message.created_at + timedelta(seconds=2)
        self.reader_participant.save(update_fields=["last_read_at"])
        self.client.force_authenticate(self.sender)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["read_count"], 1)
        self.assertEqual(response.data["read_by"][0]["user_id"], str(self.reader.public_id))

    def test_outsider_cannot_see_read_receipts(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_read_marker_before_message_does_not_count(self):
        self.reader_participant.last_read_at = self.message.created_at - timedelta(seconds=2)
        self.reader_participant.save(update_fields=["last_read_at"])
        self.client.force_authenticate(self.sender)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["read_count"], 0)

    def test_sender_is_not_counted_as_reader(self):
        Participant.objects.filter(
            conversation=self.conversation,
            user=self.sender,
        ).update(last_read_at=self.message.created_at + timedelta(seconds=1))
        self.client.force_authenticate(self.sender)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["read_count"], 0)


class MessageReportModerationTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="moderation-sender", password="Strong-pass-928!")
        self.reporter = User.objects.create_user(username="moderation-reporter", password="Strong-pass-928!")
        self.staff = User.objects.create_user(
            username="moderation-staff",
            password="Strong-pass-928!",
            is_staff=True,
        )
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="گفتگوی بررسی گزارش",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.reporter)
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.sender,
            body="پیام گزارش‌شده",
        )
        self.report = MessageReport.objects.create(
            message=self.message,
            reporter=self.reporter,
            reason=MessageReport.Reason.SPAM,
            details="گزارش آزمایشی",
        )

    def test_regular_user_cannot_list_or_review_reports(self):
        self.client.force_authenticate(self.reporter)
        listing = self.client.get("/api/v1/messaging/moderation/message-reports/")
        review = self.client.patch(
            f"/api/v1/messaging/moderation/message-reports/{self.report.pk}/",
            {"status": "actioned"},
            format="json",
        )
        self.assertEqual(listing.status_code, 403)
        self.assertEqual(review.status_code, 403)

    def test_staff_can_list_pending_reports(self):
        self.client.force_authenticate(self.staff)
        response = self.client.get("/api/v1/messaging/moderation/message-reports/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], self.report.pk)
        self.assertEqual(response.data[0]["status"], MessageReport.Status.PENDING)

    def test_staff_review_records_actor_and_timestamp(self):
        self.client.force_authenticate(self.staff)
        response = self.client.patch(
            f"/api/v1/messaging/moderation/message-reports/{self.report.pk}/",
            {"status": "actioned"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, MessageReport.Status.ACTIONED)
        self.assertEqual(self.report.reviewed_by, self.staff)
        self.assertIsNotNone(self.report.reviewed_at)

    def test_pending_is_not_an_allowed_final_review_status(self):
        self.client.force_authenticate(self.staff)
        response = self.client.patch(
            f"/api/v1/messaging/moderation/message-reports/{self.report.pk}/",
            {"status": "pending"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, MessageReport.Status.PENDING)
        self.assertIsNone(self.report.reviewed_by)
        self.assertIsNone(self.report.reviewed_at)


class CommunityGroupArchiveTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="archive-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="archive-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="archive-outsider", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه بایگانی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            group_type=CommunityGroup.GroupType.TOPIC,
        )
        Participant.objects.create(conversation=conversation, user=self.owner, role=Participant.Role.ADMIN)
        Participant.objects.create(conversation=conversation, user=self.member, role=Participant.Role.MEMBER)
        self.message = Message.objects.create(
            conversation=conversation,
            sender=self.owner,
            body="تاریخچه گروه باید بماند",
        )
        self.archive_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/archive/"
        self.restore_url = f"/api/v1/messaging/community/groups/{conversation.public_id}/restore/"
        self.messages_url = f"/api/v1/messaging/conversations/{conversation.public_id}/messages/"

    def test_owner_can_archive_group_and_history_remains_readable(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.archive_url, {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.group.refresh_from_db()
        self.assertFalse(self.group.is_active)
        history = self.client.get(self.messages_url)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(history.data["results"][0]["body"], "تاریخچه گروه باید بماند")

    def test_archived_group_rejects_new_messages(self):
        self.group.is_active = False
        self.group.save(update_fields=["is_active"])
        self.client.force_authenticate(self.member)
        response = self.client.post(
            self.messages_url,
            {"body": "پیام جدید بعد از بایگانی"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Message.objects.filter(conversation=self.group.conversation).count(), 1)

    def test_regular_member_cannot_archive_or_restore_group(self):
        self.client.force_authenticate(self.member)
        archived = self.client.post(self.archive_url, {}, format="json")
        restored = self.client.post(self.restore_url, {}, format="json")
        self.assertEqual(archived.status_code, 403)
        self.assertEqual(restored.status_code, 403)
        self.assertTrue(self.group.is_active)

    def test_owner_can_restore_archived_group(self):
        self.group.is_active = False
        self.group.save(update_fields=["is_active"])
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.restore_url, {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.group.refresh_from_db()
        self.assertTrue(self.group.is_active)
        sent = self.client.post(self.messages_url, {"body": "پیام پس از بازگردانی"}, format="json")
        self.assertEqual(sent.status_code, 201)

    def test_archived_group_is_hidden_from_public_group_list(self):
        self.group.is_active = False
        self.group.save(update_fields=["is_active"])
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            str(self.group.conversation.public_id),
            [item["public_id"] for item in response.data],
        )

    def test_non_participant_cannot_detect_group_through_archive_endpoint(self):
        self.client.force_authenticate(self.outsider)
        existing = self.client.post(self.archive_url, {}, format="json")
        missing = self.client.post(
            "/api/v1/messaging/community/groups/00000000-0000-0000-0000-000000000001/archive/",
            {}, format="json"
        )
        self.assertEqual(existing.status_code, 404)
        self.assertEqual(missing.status_code, 404)


class CommunityGroupMembersTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="members-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="members-member", password="Strong-pass-928!")
        self.inactive = User.objects.create_user(username="members-inactive", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="members-outsider", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه فهرست اعضا",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=conversation,
            created_by=self.owner,
            group_type=CommunityGroup.GroupType.TOPIC,
        )
        Participant.objects.create(
            conversation=conversation,
            user=self.owner,
            role=Participant.Role.ADMIN,
        )
        Participant.objects.create(
            conversation=conversation,
            user=self.member,
            role=Participant.Role.MEMBER,
        )
        Participant.objects.create(
            conversation=conversation,
            user=self.inactive,
            role=Participant.Role.MEMBER,
            is_active=False,
        )
        self.url = f"/api/v1/messaging/community/groups/{conversation.public_id}/members/"

    def test_active_member_can_list_active_group_members(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        members = {item["user_id"] for item in response.data["results"]}
        self.assertEqual(members, {str(self.owner.public_id), str(self.member.public_id)})
        self.assertNotIn("last_read_at", response.data["results"][0])

    def test_non_member_cannot_list_group_members(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_inactive_member_cannot_list_group_members(self):
        self.client.force_authenticate(self.inactive)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_non_member_cannot_discover_group_title_or_existence(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_member_can_see_only_groups_they_belong_to(self):
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["public_id"], str(self.group.conversation.public_id))

class RevokedTeamConversationAccessTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="team-chat-owner", password="Strong-pass-928!")
        self.removed = User.objects.create_user(username="team-chat-removed", password="Strong-pass-928!")
        idea = Idea.objects.create(
            owner=self.owner,
            title="ایده آزمایشی تیم",
            summary="خلاصه ایده آزمایشی",
            description="شرح ایده آزمایشی",
        )
        self.team = Team.objects.create(
            idea=idea,
            owner=self.owner,
            title="تیم آزمایشی",
        )
        TeamMembership.objects.create(team=self.team, user=self.owner, role="owner")
        membership = TeamMembership.objects.create(team=self.team, user=self.removed)
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گفتگوی تیم آزمایشی",
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=self.team.public_id,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        self.removed_participant = Participant.objects.create(
            conversation=self.conversation,
            user=self.removed,
        )
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.owner,
            body="پیام تیمی محرمانه",
        )
        self.heartbeat_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/heartbeat/"
        self.presence_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/presence/"
        self.pinned_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/pinned-messages/"
        self.messages_url = f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        membership.delete()

    def test_removed_team_member_cannot_access_any_conversation_surface(self):
        self.client.force_authenticate(self.removed)
        responses = [
            self.client.get("/api/v1/messaging/conversations/"),
            self.client.get(self.messages_url),
            self.client.get(self.presence_url),
            self.client.post(self.heartbeat_url, {}, format="json"),
            self.client.get(self.pinned_url),
            self.client.get(f"/api/v1/messaging/messages/{self.message.public_id}/read-receipts/"),
            self.client.post(
                f"/api/v1/messaging/conversations/{self.conversation.public_id}/typing/",
                {"is_typing": True},
                format="json",
            ),
        ]
        self.assertEqual([response.status_code for response in responses], [200, 404, 404, 404, 404, 404, 404])
        conversation_rows = (
            responses[0].data.get("results", [])
            if isinstance(responses[0].data, dict)
            else responses[0].data
        )
        self.assertNotIn(
            str(self.conversation.public_id),
            [item["public_id"] for item in conversation_rows],
        )

    def test_team_owner_keeps_access_after_member_is_removed(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.messages_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["body"], "پیام تیمی محرمانه")



class StaleContextConversationAccessTests(APITestCase):
    """فعال‌بودن Participant نباید دسترسی منقضی‌شده به زمینه‌های کاری را زنده نگه دارد."""

    def setUp(self):
        import uuid
        self.owner = User.objects.create_user(
            username="stale-context-owner",
            password="Strong-pass-928!",
        )
        self.member = User.objects.create_user(
            username="stale-context-member",
            password="Strong-pass-928!",
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گفتگوی تیمی",
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=uuid.uuid4(),  # تیم متناظر وجود ندارد؛ دسترسی زمینه‌ای نامعتبر است.
        )
        Participant.objects.create(
            conversation=self.conversation,
            user=self.member,
            is_active=True,
        )
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.member,
            body="پیام تیمی",
        )
        self.client.force_authenticate(self.member)

    def test_stale_team_member_cannot_edit_message(self):
        response = self.client.post(
            f"/api/v1/messaging/messages/{self.message.public_id}/",
            {"body": "تغییر غیرمجاز"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.message.refresh_from_db()
        self.assertEqual(self.message.body, "پیام تیمی")

    def test_stale_team_member_cannot_delete_message(self):
        response = self.client.delete(
            f"/api/v1/messaging/messages/{self.message.public_id}/"
        )
        self.assertEqual(response.status_code, 404)
        self.message.refresh_from_db()
        self.assertIsNone(self.message.deleted_at)

    def test_stale_team_member_cannot_mark_conversation_as_read(self):
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/read/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        participant = Participant.objects.get(
            conversation=self.conversation,
            user=self.member,
        )
        self.assertIsNone(participant.last_read_at)

    def test_stale_team_member_cannot_download_message_attachment(self):
        document = SecureDocument.objects.create(
            owner=self.member,
            title="فایل تیم",
        )
        document.file.save(
            "team-private.txt",
            SimpleUploadedFile("team-private.txt", b"private-team-data"),
            save=True,
        )
        MessageAttachment.objects.create(
            message=self.message,
            document=document,
            attached_by=self.member,
        )
        response = self.client.get(
            f"/api/v1/messaging/messages/{self.message.public_id}/attachments/{document.public_id}/download/"
        )
        self.assertEqual(response.status_code, 404)


class MessageEditHistoryTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="edit-owner",
            password="Strong-pass-928!",
        )
        self.member = User.objects.create_user(
            username="edit-member",
            password="Strong-pass-928!",
        )
        self.outsider = User.objects.create_user(
            username="edit-outsider",
            password="Strong-pass-928!",
        )
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="تاریخچه پیام",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.owner,
            body="نسخه اول",
        )

    def test_edit_preserves_previous_body_and_exposes_history_to_members(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/messages/{self.message.public_id}/",
            {"body": "نسخه دوم"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.message.refresh_from_db()
        self.assertEqual(self.message.body, "نسخه دوم")
        self.assertEqual(self.message.edit_history.count(), 1)
        self.assertEqual(self.message.edit_history.first().previous_body, "نسخه اول")

        self.client.force_authenticate(self.member)
        history = self.client.get(
            f"/api/v1/messaging/messages/{self.message.public_id}/edit-history/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data), 1)
        self.assertEqual(history.data[0]["previous_body"], "نسخه اول")

    def test_unchanged_message_does_not_create_empty_history_entry(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/messages/{self.message.public_id}/",
            {"body": "نسخه اول"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.message.edit_history.count(), 0)

    def test_non_member_cannot_read_edit_history(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(
            f"/api/v1/messaging/messages/{self.message.public_id}/edit-history/"
        )
        self.assertEqual(response.status_code, 404)
