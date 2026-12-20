from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Notification
from apps.messaging.models import Conversation, Participant

User = get_user_model()


class NotificationAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="notification-owner", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="notification-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="عنوان محرمانه گفتگو",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        self.owner_participant = Participant.objects.create(
            conversation=self.conversation, user=self.owner
        )
        self.own_unread = Notification.objects.create(
            recipient=self.owner,
            notification_type=Notification.Type.MESSAGE,
            title="اعلان خوانده‌نشده",
            body="متن اعلان",
            target_type="conversation",
            target_id=str(self.conversation.public_id),
        )
        self.own_read = Notification.objects.create(
            recipient=self.owner,
            notification_type=Notification.Type.SYSTEM,
            title="اعلان خوانده‌شده",
            is_read=True,
        )
        self.foreign = Notification.objects.create(
            recipient=self.other,
            notification_type=Notification.Type.SYSTEM,
            title="اعلان کاربر دیگر",
        )

    def test_list_and_unread_count_are_scoped_to_current_user(self):
        self.client.force_authenticate(self.owner)
        listing = self.client.get("/api/v1/notifications/")
        count = self.client.get("/api/v1/notifications/unread-count/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(count.status_code, 200)
        self.assertEqual(count.data["unread_count"], 1)
        ids = [item["public_id"] for item in listing.data["results"]]
        self.assertIn(str(self.own_unread.public_id), ids)
        self.assertIn(str(self.own_read.public_id), ids)
        self.assertNotIn(str(self.foreign.public_id), ids)

    def test_user_cannot_mark_another_users_notification_read(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/notifications/{self.foreign.public_id}/read/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.foreign.refresh_from_db()
        self.assertFalse(self.foreign.is_read)

    def test_mark_one_notification_read_updates_timestamp_and_count(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/notifications/{self.own_unread.public_id}/read/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.own_unread.refresh_from_db()
        self.assertTrue(self.own_unread.is_read)
        self.assertIsNotNone(self.own_unread.read_at)
        count = self.client.get("/api/v1/notifications/unread-count/")
        self.assertEqual(count.data["unread_count"], 0)

    def test_mark_all_read_only_updates_current_users_notifications(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/notifications/read-all/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.own_unread.refresh_from_db()
        self.own_read.refresh_from_db()
        self.foreign.refresh_from_db()
        self.assertTrue(self.own_unread.is_read)
        self.assertTrue(self.own_read.is_read)
        self.assertFalse(self.foreign.is_read)
        self.assertIsNotNone(self.own_unread.read_at)

    def test_repeated_read_is_idempotent(self):
        self.client.force_authenticate(self.owner)
        first = self.client.post(
            f"/api/v1/notifications/{self.own_unread.public_id}/read/",
            {},
            format="json",
        )
        self.own_unread.refresh_from_db()
        first_read_at = self.own_unread.read_at
        second = self.client.post(
            f"/api/v1/notifications/{self.own_unread.public_id}/read/",
            {},
            format="json",
        )
        self.own_unread.refresh_from_db()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(self.own_unread.read_at, first_read_at)

    def test_message_notification_is_hidden_after_membership_is_revoked(self):
        self.client.force_authenticate(self.owner)
        self.owner_participant.is_active = False
        self.owner_participant.save(update_fields=["is_active"])
        listing = self.client.get("/api/v1/notifications/")
        count = self.client.get("/api/v1/notifications/unread-count/")
        read = self.client.post(
            f"/api/v1/notifications/{self.own_unread.public_id}/read/",
            {}, format="json"
        )
        self.assertEqual(listing.status_code, 200)
        self.assertNotIn(
            str(self.own_unread.public_id),
            [item["public_id"] for item in listing.data["results"]],
        )
        self.assertEqual(count.data["unread_count"], 0)
        self.assertEqual(read.status_code, 404)

