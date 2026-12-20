from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import AccountSession, PlatformAdministrator, SecurityAuditEvent

User = get_user_model()


class PlatformAdminUserDetailTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_user(
            username="founder-detail-test", password="Strong-Password-928!"
        )
        PlatformAdministrator.objects.create(
            user=self.admin_user,
            seat=PlatformAdministrator.Seat.FOUNDER_ONE,
            profile_completed=True,
        )
        self.target = User.objects.create_user(
            username="target-detail-test",
            password="Strong-Password-928!",
            email="target@example.test",
            phone_number="+989121234567",
            phone_verified=True,
            display_name="کاربر آزمایشی",
        )
        self.url = f"/api/v1/accounts/platform-admin/users/{self.target.public_id}/"

    def test_founder_can_read_profile_sessions_and_security_events(self):
        now = timezone.now()
        AccountSession.objects.create(
            user=self.target,
            refresh_jti="detail-test-refresh-jti",
            ip_address="192.0.2.10",
            user_agent="Test browser",
            expires_at=now + timedelta(days=1),
        )
        SecurityAuditEvent.objects.create(
            user=self.target,
            event_type=SecurityAuditEvent.EventType.PASSWORD_LOGIN,
            success=True,
            ip_address="192.0.2.10",
            user_agent="Test browser",
        )
        self.client.force_authenticate(self.admin_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["username"], self.target.username)
        self.assertEqual(len(response.data["sessions"]), 1)
        self.assertEqual(len(response.data["security_events"]), 1)
        self.assertNotIn("refresh_jti", str(response.data))
        self.assertNotIn("password", str(response.data).lower())

    def test_ordinary_account_gets_not_found(self):
        ordinary = User.objects.create_user(
            username="ordinary-detail-test", password="Strong-Password-928!"
        )
        self.client.force_authenticate(ordinary)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_incomplete_founder_profile_is_denied(self):
        self.admin_user.platform_administrator.profile_completed = False
        self.admin_user.platform_administrator.save(update_fields=["profile_completed"])
        self.client.force_authenticate(self.admin_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_founder_accounts_are_not_exposed_as_regular_users(self):
        second_admin_user = User.objects.create_user(
            username="second-founder-detail-test", password="Strong-Password-928!"
        )
        PlatformAdministrator.objects.create(
            user=second_admin_user,
            seat=PlatformAdministrator.Seat.FOUNDER_TWO,
            profile_completed=True,
        )
        self.client.force_authenticate(self.admin_user)

        response = self.client.get(
            f"/api/v1/accounts/platform-admin/users/{second_admin_user.public_id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_missing_user_returns_not_found(self):
        import uuid
        self.client.force_authenticate(self.admin_user)

        response = self.client.get(f"/api/v1/accounts/platform-admin/users/{uuid.uuid4()}/")

        self.assertEqual(response.status_code, 404)
