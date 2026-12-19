from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import CommunityGroup, Conversation, Message, Participant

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


class GuestAccessPolicyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="guest-policy-owner", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه عمومی قابل مشاهده",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        CommunityGroup.objects.create(conversation=self.conversation, created_by=self.owner)

    def test_guest_can_browse_public_groups(self):
        response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["public_id"], str(self.conversation.public_id))

    def test_guest_cannot_create_or_join_a_group(self):
        create = self.client.post("/api/v1/messaging/community/groups/create/", {
            "title": "گروه مهمان",
            "group_type": "professional",
        }, format="json")
        join = self.client.post(
            "/api/v1/messaging/community/groups/" + str(self.conversation.public_id) + "/join/",
            {}, format="json"
        )
        self.assertEqual(create.status_code, 401)
        self.assertEqual(join.status_code, 401)

    def test_guest_cannot_read_private_conversation_messages(self):
        private_conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گفتگوی خصوصی",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=private_conversation, user=self.owner)
        response = self.client.get(
            "/api/v1/messaging/conversations/" + str(private_conversation.public_id) + "/messages/"
        )
        self.assertEqual(response.status_code, 401)

from apps.ideas.models import Idea
from apps.teams.models import Team, TeamMembership


class TeamConversationMembershipSyncTests(APITestCase):
    def test_removed_team_member_is_deactivated_in_team_conversation(self):
        owner = User.objects.create_user(username="team-chat-owner", password="Strong-pass-928!")
        active_member = User.objects.create_user(username="team-chat-active", password="Strong-pass-928!")
        former_member = User.objects.create_user(username="team-chat-former", password="Strong-pass-928!")
        idea = Idea.objects.create(
            owner=owner, title="Team chat idea", summary="Summary", description="Description"
        )
        team = Team.objects.create(idea=idea, owner=owner, title="Team chat")
        TeamMembership.objects.create(team=team, user=active_member)
        conversation = Conversation.objects.create(
            created_by=owner,
            title="Team conversation",
            conversation_type=Conversation.ConversationType.TEAM,
            context_public_id=team.public_id,
        )
        Participant.objects.create(conversation=conversation, user=owner)
        Participant.objects.create(conversation=conversation, user=active_member)
        former_participant = Participant.objects.create(
            conversation=conversation, user=former_member, is_active=True
        )

        self.client.force_authenticate(owner)
        response = self.client.post(
            "/api/v1/messaging/conversations/team/" + str(team.public_id) + "/",
            {}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        former_participant.refresh_from_db()
        self.assertFalse(former_participant.is_active)
        self.assertTrue(
            Participant.objects.get(conversation=conversation, user=active_member).is_active
        )


class RevokedParticipantSerializationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="serial-owner", password="Strong-pass-928!")
        self.active = User.objects.create_user(username="serial-active", password="Strong-pass-928!")
        self.removed = User.objects.create_user(username="serial-removed", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="Member visibility test",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner, is_active=True)
        Participant.objects.create(conversation=self.conversation, user=self.active, is_active=True)
        Participant.objects.create(conversation=self.conversation, user=self.removed, is_active=False)

    def test_conversation_payload_contains_only_active_participants(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/messaging/conversations/")
        self.assertEqual(response.status_code, 200)
        results = response.data.get("results", response.data)
        conversation_data = next(
            item for item in results if item["public_id"] == str(self.conversation.public_id)
        )
        participant_ids = {item["user_id"] for item in conversation_data["participants"]}
        self.assertEqual(participant_ids, {str(self.owner.public_id), str(self.active.public_id)})
        self.assertNotIn(str(self.removed.public_id), participant_ids)


import tempfile
from types import SimpleNamespace
from unittest.mock import patch
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import MessageAttachment


class MessageAttachmentSecurityTests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="attachment-sender", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="attachment-member", password="Strong-pass-928!")
        self.outsider = User.objects.create_user(username="attachment-outsider", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.sender,
            title="Attachment conversation",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.sender)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        self.message = Message.objects.create(
            conversation=self.conversation, sender=self.sender, body="پیام دارای پیوست"
        )
        self.attachments_url = (
            f"/api/v1/messaging/conversations/{self.conversation.public_id}"
            f"/messages/{self.message.public_id}/attachments/"
        )
        self.temp_storage = tempfile.TemporaryDirectory()
        self.storage = MessageAttachment._meta.get_field("file").storage
        self.storage._location = self.temp_storage.name
        self.storage.__dict__.pop("location", None)

    def tearDown(self):
        self.temp_storage.cleanup()

    @patch("apps.messaging.views.scan_message_attachment", return_value=MessageAttachment.ScanStatus.PENDING)
    def test_sender_uploads_valid_file_but_it_stays_pending(self, mocked_scan):
        self.client.force_authenticate(self.sender)
        response = self.client.post(self.attachments_url, {
            "file": SimpleUploadedFile("report.pdf", b"%PDF-1.7 safe sample"),
        }, format="multipart")
        self.assertEqual(response.status_code, 201)
        attachment = MessageAttachment.objects.get(public_id=response.data["public_id"])
        self.assertEqual(attachment.scan_status, MessageAttachment.ScanStatus.PENDING)
        self.assertTrue(attachment.file.storage.exists(attachment.file.name))

    def test_non_sender_cannot_attach_file_to_another_users_message(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(self.attachments_url, {
            "file": SimpleUploadedFile("report.pdf", b"%PDF-1.7 safe sample"),
        }, format="multipart")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(MessageAttachment.objects.exists())

    def test_spoofed_file_extension_is_rejected(self):
        self.client.force_authenticate(self.sender)
        response = self.client.post(self.attachments_url, {
            "file": SimpleUploadedFile("fake.pdf", b"MZ executable content"),
        }, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(MessageAttachment.objects.exists())

    def test_outsider_cannot_list_or_download_attachment(self):
        attachment = MessageAttachment.objects.create(
            message=self.message, uploaded_by=self.sender,
            original_name="report.pdf", content_type="application/pdf",
            size=19, scan_status=MessageAttachment.ScanStatus.CLEAN,
        )
        attachment.file.save("report.pdf", SimpleUploadedFile("report.pdf", b"%PDF-1.7 safe sample"), save=True)
        self.client.force_authenticate(self.outsider)
        listing = self.client.get(self.attachments_url)
        download = self.client.get(f"/api/v1/messaging/attachments/{attachment.public_id}/download/")
        self.assertEqual(listing.status_code, 404)
        self.assertEqual(download.status_code, 404)

    def test_pending_attachment_cannot_be_downloaded_by_member(self):
        attachment = MessageAttachment.objects.create(
            message=self.message, uploaded_by=self.sender,
            original_name="pending.pdf", content_type="application/pdf",
            size=19, scan_status=MessageAttachment.ScanStatus.PENDING,
        )
        self.client.force_authenticate(self.member)
        response = self.client.get(f"/api/v1/messaging/attachments/{attachment.public_id}/download/")
        self.assertEqual(response.status_code, 404)

    def test_clean_attachment_can_be_downloaded_by_active_member(self):
        attachment = MessageAttachment.objects.create(
            message=self.message, uploaded_by=self.sender,
            original_name="report.pdf", content_type="application/pdf",
            size=19, scan_status=MessageAttachment.ScanStatus.CLEAN,
        )
        attachment.file.save("report.pdf", SimpleUploadedFile("report.pdf", b"%PDF-1.7 safe sample"), save=True)
        self.client.force_authenticate(self.member)
        response = self.client.get(f"/api/v1/messaging/attachments/{attachment.public_id}/download/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"%PDF-1.7 safe sample")
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_removed_member_cannot_download_clean_attachment(self):
        attachment = MessageAttachment.objects.create(
            message=self.message, uploaded_by=self.sender,
            original_name="report.pdf", content_type="application/pdf",
            size=19, scan_status=MessageAttachment.ScanStatus.CLEAN,
        )
        attachment.file.save("report.pdf", SimpleUploadedFile("report.pdf", b"%PDF-1.7 safe sample"), save=True)
        Participant.objects.filter(conversation=self.conversation, user=self.member).update(is_active=False)
        self.client.force_authenticate(self.member)
        response = self.client.get(f"/api/v1/messaging/attachments/{attachment.public_id}/download/")
        self.assertEqual(response.status_code, 404)


class MessageAttachmentScannerTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="scanner-owner", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=self.user, title="Scanner test",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        message = Message.objects.create(conversation=conversation, sender=self.user, body="scan")
        self.temp_storage = tempfile.TemporaryDirectory()
        self.storage = MessageAttachment._meta.get_field("file").storage
        self.storage._location = self.temp_storage.name
        self.storage.__dict__.pop("location", None)
        self.attachment = MessageAttachment.objects.create(
            message=message, uploaded_by=self.user, original_name="scan.pdf",
            content_type="application/pdf", size=19,
        )
        self.attachment.file.save(
            "scan.pdf", SimpleUploadedFile("scan.pdf", b"%PDF-1.7 safe sample"), save=True
        )

    def tearDown(self):
        self.temp_storage.cleanup()

    @patch("apps.messaging.scanning.subprocess.run", return_value=SimpleNamespace(returncode=0))
    def test_clean_scan_releases_attachment(self, mocked_run):
        from .scanning import scan_message_attachment
        result = scan_message_attachment(self.attachment)
        self.attachment.refresh_from_db()
        self.assertEqual(result, MessageAttachment.ScanStatus.CLEAN)
        self.assertEqual(self.attachment.scan_status, MessageAttachment.ScanStatus.CLEAN)

    @patch("apps.messaging.scanning.subprocess.run", return_value=SimpleNamespace(returncode=1))
    def test_infected_scan_rejects_and_deletes_file(self, mocked_run):
        from .scanning import scan_message_attachment
        result = scan_message_attachment(self.attachment)
        self.attachment.refresh_from_db()
        self.assertEqual(result, MessageAttachment.ScanStatus.REJECTED)
        self.assertEqual(self.attachment.scan_status, MessageAttachment.ScanStatus.REJECTED)
        self.assertFalse(self.attachment.file)

    @patch("apps.messaging.scanning.subprocess.run", side_effect=FileNotFoundError)
    def test_missing_scanner_keeps_attachment_pending(self, mocked_run):
        from .scanning import scan_message_attachment
        result = scan_message_attachment(self.attachment)
        self.attachment.refresh_from_db()
        self.assertEqual(result, MessageAttachment.ScanStatus.PENDING)
        self.assertEqual(self.attachment.scan_status, MessageAttachment.ScanStatus.PENDING)
