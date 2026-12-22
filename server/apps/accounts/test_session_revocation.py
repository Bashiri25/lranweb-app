from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.test import TestCase
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient

from .token_views import create_session_tokens

User = get_user_model()


class SessionRevocationIntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="session-revocation-user",
            email="session-revocation@example.test",
            password="Old-Strong-Password-928!",
        )
        self.first = create_session_tokens(self.user)
        self.second = create_session_tokens(self.user)
        self.client = APIClient()
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {self.first['access']}"
        )

    def assert_access_token_revoked(self, access_token):
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        response = client.get("/api/v1/accounts/me/")
        self.assertEqual(response.status_code, 401)

    def test_logout_revokes_only_the_current_access_token_immediately(self):
        response = self.client.post(
            "/api/v1/accounts/logout/",
            {"refresh": self.first["refresh"]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assert_access_token_revoked(self.first["access"])

        other_client = APIClient()
        other_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {self.second['access']}"
        )
        self.assertEqual(
            other_client.get("/api/v1/accounts/me/").status_code, 200
        )

    def test_logout_all_revokes_every_access_token_immediately(self):
        response = self.client.post(
            "/api/v1/accounts/logout-all/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assert_access_token_revoked(self.first["access"])
        self.assert_access_token_revoked(self.second["access"])

    def test_password_reset_revokes_existing_access_tokens_immediately(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        response = APIClient().post(
            "/api/v1/accounts/password/reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "New-Strong-Password-928!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assert_access_token_revoked(self.first["access"])
        self.assert_access_token_revoked(self.second["access"])
