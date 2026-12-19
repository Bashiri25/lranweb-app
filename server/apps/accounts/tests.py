from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from rest_framework.test import APITestCase

User = get_user_model()

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   PASSWORD_RESET_FRONTEND_URL="https://example.test/reset")
class PasswordResetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reset-user", email="reset@example.test",
                                             password="Old-Strong-Password-928!")
    def test_request_sends_reset_email_for_existing_account(self):
        response = self.client.post("/api/v1/accounts/password/reset/",
                                    {"email": "reset@example.test"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("uid=", mail.outbox[0].body)
        self.assertIn("token=", mail.outbox[0].body)
    def test_unknown_email_returns_same_generic_response(self):
        response = self.client.post("/api/v1/accounts/password/reset/",
                                    {"email": "missing@example.test"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
    def test_valid_token_changes_password(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        response = self.client.post("/api/v1/accounts/password/reset/confirm/", {
            "uid": uid, "token": token, "new_password": "New-Strong-Password-928!"
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("New-Strong-Password-928!"))
    def test_invalid_token_is_rejected(self):
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        response = self.client.post("/api/v1/accounts/password/reset/confirm/", {
            "uid": uid, "token": "invalid-token", "new_password": "New-Strong-Password-928!"
        }, format="json")
        self.assertEqual(response.status_code, 400)
