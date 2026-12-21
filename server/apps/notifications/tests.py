from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Notification

User = get_user_model()


class NotificationPrivacyAndWorkflowTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="notification-owner", password="StrongPass123!"
        )
        self.other = User.objects.create_user(
            username="notification-other", password="StrongPass123!"
        )
        self.own_unread = Notification.objects.create(
            recipient=self.owner,
            notification_type=Notification.Type.SYSTEM,
            title="اعلان خوانده‌نشده",
        )
        self.own_read = Notification.objects.create(
            recipient=self.owner,
            notification_type=Notification.Type.IDEA,
            title="اعلان خوانده‌شده",
            is_read=True,
        )
        self.other_unread = Notification.objects.create(
            recipient=self.other,
            notification_type=Notification.Type.SYSTEM,
            title="اعلان خصوصی کاربر دیگر",
        )
        self.client = APIClient()

    def test_list_only_returns_authenticated_users_notifications(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/notifications/")
        self.assertEqual(response.status_code, 200)
        returned_ids = {
            item["public_id"] for item in response.data["results"]
        }
        self.assertEqual(
            returned_ids,
            {str(self.own_unread.public_id), str(self.own_read.public_id)},
        )
        self.assertNotIn(
            str(self.other_unread.public_id), returned_ids
        )

    def test_unread_filter_returns_only_own_unread_notifications(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(
            "/api/v1/notifications/?unread_only=true"
        )
        self.assertEqual(response.status_code, 200)
        returned_ids = {
            item["public_id"] for item in response.data["results"]
        }
        self.assertEqual(returned_ids, {str(self.own_unread.public_id)})

    def test_invalid_unread_filter_is_rejected(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(
            "/api/v1/notifications/?unread_only=maybe"
        )
        self.assertEqual(response.status_code, 400)

    def test_user_cannot_mark_another_users_notification_as_read(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/notifications/{self.other_unread.public_id}/read/"
        )
        self.assertEqual(response.status_code, 404)
        self.other_unread.refresh_from_db()
        self.assertFalse(self.other_unread.is_read)
        self.assertIsNone(self.other_unread.read_at)

    def test_read_all_changes_only_current_users_unread_notifications(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/notifications/read-all/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["updated_count"], 1)

        self.own_unread.refresh_from_db()
        self.other_unread.refresh_from_db()
        self.assertTrue(self.own_unread.is_read)
        self.assertIsNotNone(self.own_unread.read_at)
        self.assertFalse(self.other_unread.is_read)

    def test_unread_count_is_scoped_to_authenticated_user(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(
            "/api/v1/notifications/unread-count/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["unread_count"], 1)

    def test_anonymous_user_cannot_list_notifications(self):
        response = self.client.get("/api/v1/notifications/")
        self.assertEqual(response.status_code, 401)
