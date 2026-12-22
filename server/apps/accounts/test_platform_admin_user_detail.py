from datetime import timedelta
import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import SecurityAuditEvent, UserSession
from apps.marketplace.models import PlatformAdminAccount

User = get_user_model()


class PlatformAdminUserDetailTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin_user = User.objects.create_user(
            username="founder-detail-test", password="Strong-Password-928!"
        )
        PlatformAdminAccount.objects.create(
            user=self.admin_user,
            slot=PlatformAdminAccount.Slot.FIRST,
            display_name="مدیر اصلی اول",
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

    def authenticate_admin(self):
        self.client.force_authenticate(
            self.admin_user, token={"platform_admin_mfa": True}
        )

    def test_primary_admin_can_read_profile_sessions_and_security_events(self):
        now = timezone.now()
        UserSession.objects.create(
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
        self.authenticate_admin()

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
        self.client.force_authenticate(
            ordinary, token={"platform_admin_mfa": True}
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_incomplete_primary_admin_profile_is_denied(self):
        account = PlatformAdminAccount.objects.get(user=self.admin_user)
        account.profile_completed = False
        account.save(update_fields=["profile_completed", "updated_at"])
        self.authenticate_admin()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_primary_admin_accounts_are_not_exposed_as_regular_users(self):
        second_admin_user = User.objects.create_user(
            username="second-founder-detail-test", password="Strong-Password-928!"
        )
        PlatformAdminAccount.objects.create(
            user=second_admin_user,
            slot=PlatformAdminAccount.Slot.SECOND,
            display_name="مدیر اصلی دوم",
            profile_completed=True,
        )
        self.authenticate_admin()

        response = self.client.get(
            f"/api/v1/accounts/platform-admin/users/{second_admin_user.public_id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_missing_user_returns_not_found(self):
        self.authenticate_admin()

        response = self.client.get(f"/api/v1/accounts/platform-admin/users/{uuid.uuid4()}/")

        self.assertEqual(response.status_code, 404)
