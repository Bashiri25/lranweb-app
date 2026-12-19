from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()


class SelfManagedAccountTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="self-managed-user",
            password="Original-Strong-Password-928!",
            email="old-profile@example.test",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_user_can_choose_own_username_and_profile_details(self):
        response = self.client.patch("/api/v1/accounts/me/", {
            "username": "my-new-username",
            "display_name": "نام نمایشی دلخواه",
            "email": "new-profile@example.test",
            "city": "کرج",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "my-new-username")
        self.assertEqual(self.user.display_name, "نام نمایشی دلخواه")
        self.assertEqual(self.user.email, "new-profile@example.test")
        self.assertEqual(self.user.city, "کرج")

    def test_username_must_remain_unique(self):
        User.objects.create_user(username="already-taken", password="Strong-Password-928!")
        response = self.client.patch("/api/v1/accounts/me/", {
            "username": "already-taken",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_user_can_change_password_only_with_current_password(self):
        denied = self.client.post("/api/v1/accounts/password/change/", {
            "current_password": "wrong-password",
            "new_password": "Another-Strong-Password-928!",
        }, format="json")
        self.assertEqual(denied.status_code, 400)

        changed = self.client.post("/api/v1/accounts/password/change/", {
            "current_password": "Original-Strong-Password-928!",
            "new_password": "Another-Strong-Password-928!",
        }, format="json")
        self.assertEqual(changed.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Another-Strong-Password-928!"))
        self.assertFalse(self.user.check_password("Original-Strong-Password-928!"))
