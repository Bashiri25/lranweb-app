from rest_framework.test import APITestCase


class GuestNotificationPrivacyTests(APITestCase):
    def test_guest_cannot_read_notifications_or_unread_counts(self):
        listing = self.client.get("/api/v1/notifications/")
        count = self.client.get("/api/v1/notifications/unread-count/")
        self.assertEqual(listing.status_code, 401)
        self.assertEqual(count.status_code, 401)

    def test_guest_cannot_mark_notifications_as_read(self):
        read_all = self.client.post("/api/v1/notifications/read-all/", {}, format="json")
        self.assertEqual(read_all.status_code, 401)
