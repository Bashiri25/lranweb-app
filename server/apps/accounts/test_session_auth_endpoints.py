from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import UserSession
from .token_views import create_session_tokens

User = get_user_model()


class SessionAwareJWTEndpointTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="session-endpoint-user",
            password="Strong-Password-928!",
        )
        self.client = APIClient()

    def obtain_tokens(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-endpoint-user", "password": "Strong-Password-928!"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        return response.data

    def test_password_token_endpoint_creates_a_server_side_session(self):
        tokens = self.obtain_tokens()
        refresh = RefreshToken(tokens["refresh"])
        session = UserSession.objects.get(id=refresh["sid"])

        self.assertEqual(str(session.user_id), str(self.user.pk))
        self.assertEqual(session.refresh_jti, str(refresh["jti"]))
        self.assertEqual(tokens["session_id"], str(session.id))

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        self.assertEqual(self.client.get("/api/v1/accounts/me/").status_code, 200)

    def test_refresh_rotation_updates_session_jti_and_rejects_old_token(self):
        tokens = self.obtain_tokens()
        old_refresh = tokens["refresh"]

        rotated = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(rotated.status_code, 200)
        self.assertIn("refresh", rotated.data)

        new_refresh = RefreshToken(rotated.data["refresh"])
        session = UserSession.objects.get(id=new_refresh["sid"])
        self.assertEqual(session.refresh_jti, str(new_refresh["jti"]))

        replay = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(replay.status_code, 401)

    def test_logout_cannot_revoke_another_device_session(self):
        first = create_session_tokens(self.user)
        second = create_session_tokens(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {first['access']}")

        response = self.client.post(
            "/api/v1/accounts/logout/",
            {"refresh": second["refresh"]},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        second_session = UserSession.objects.get(id=second["session_id"])
        self.assertIsNone(second_session.revoked_at)

        other_device = APIClient()
        other_device.credentials(HTTP_AUTHORIZATION=f"Bearer {second['access']}")
        self.assertEqual(other_device.get("/api/v1/accounts/me/").status_code, 200)
