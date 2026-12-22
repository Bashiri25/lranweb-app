from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from .models import PhoneVerification
from apps.ideas.models import Idea
from apps.messaging.models import Conversation, Message, Participant
from .views import _phone_digest
from .token_views import create_session_tokens
from apps.marketplace.models import PlatformAdminAccount

User = get_user_model()

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
                   PASSWORD_RESET_FRONTEND_URL="https://example.test/reset")
class PasswordResetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="reset-user", email="reset@example.test",
                                             password="Old-Strong-Password-928!")
        self.existing_refresh = RefreshToken.for_user(self.user)
    def test_request_sends_reset_email_for_existing_account(self):
        response = self.client.post("/api/v1/accounts/password/reset/", {"email": "reset@example.test"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("uid=", mail.outbox[0].body)
        self.assertIn("token=", mail.outbox[0].body)
    def test_unknown_email_returns_same_generic_response(self):
        response = self.client.post("/api/v1/accounts/password/reset/", {"email": "missing@example.test"}, format="json")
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
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=self.existing_refresh["jti"]).exists())
    def test_invalid_token_is_rejected(self):
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        response = self.client.post("/api/v1/accounts/password/reset/confirm/", {
            "uid": uid, "token": "invalid-token", "new_password": "New-Strong-Password-928!"
        }, format="json")
        self.assertEqual(response.status_code, 400)

@override_settings(SMS_BACKEND="console", DEBUG=True)
class PhoneVerificationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="phone-user", password="Strong-Password-928!")
        self.client.force_authenticate(self.user)
    def test_send_code_creates_hashed_verification_for_submitted_phone(self):
        with self.assertLogs("apps.accounts.sms", level="WARNING"):
            response = self.client.post("/api/v1/accounts/phone/send-code/",
                {"phone_number": "+989121234567"}, format="json")
        self.assertEqual(response.status_code, 200)
        record = PhoneVerification.objects.get(user=self.user)
        self.assertEqual(record.phone_number, "+989121234567")
        self.assertEqual(len(record.code_digest), 64)
        self.assertFalse(record.code_digest.isdigit())
    def test_correct_code_verifies_the_phone_stored_with_challenge(self):
        code = "123456"
        PhoneVerification.objects.create(user=self.user, phone_number="+989121234567",
            code_digest=_phone_digest(code), expires_at=timezone.now()+timedelta(minutes=3))
        response = self.client.post("/api/v1/accounts/phone/verify/", {"code": code}, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.phone_verified)
        self.assertEqual(self.user.phone_number, "+989121234567")
    def test_wrong_code_increments_attempt_count(self):
        PhoneVerification.objects.create(user=self.user, phone_number="+989121234567",
            code_digest=_phone_digest("123456"), expires_at=timezone.now()+timedelta(minutes=3))
        response = self.client.post("/api/v1/accounts/phone/verify/", {"code": "000000"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(PhoneVerification.objects.get(user=self.user).attempts, 1)
    def test_expired_code_is_rejected(self):
        PhoneVerification.objects.create(user=self.user, phone_number="+989121234567",
            code_digest=_phone_digest("123456"), expires_at=timezone.now()-timedelta(seconds=1))
        response = self.client.post("/api/v1/accounts/phone/verify/", {"code": "123456"}, format="json")
        self.assertEqual(response.status_code, 400)

@override_settings(SMS_BACKEND="console", DEBUG=True)
class LoginAndLogoutTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="otp-login", password="Strong-Password-928!",
            phone_number="+989121234567", phone_verified=True)
    def test_login_otp_returns_jwt_tokens(self):
        code = "246810"
        PhoneVerification.objects.create(user=self.user, phone_number=self.user.phone_number,
            purpose="login", code_digest=_phone_digest(code), expires_at=timezone.now()+timedelta(minutes=3))
        response = self.client.post("/api/v1/accounts/login/otp/confirm/",
            {"phone_number": self.user.phone_number, "code": code}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
    def test_logout_preserves_account_and_user_content_for_later_login(self):
        idea = Idea.objects.create(
            owner=self.user,
            title="ایده آزمایشی",
            summary="خلاصه ایده برای آزمون ماندگاری",
            description="اطلاعاتی که نباید با خروج حذف شوند.",
        )
        conversation = Conversation.objects.create(
            created_by=self.user,
            title="گفتگوی خصوصی آزمایشی",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=conversation, user=self.user)
        message = Message.objects.create(
            conversation=conversation,
            sender=self.user,
            body="این پیام پس از خروج هم باید باقی بماند.",
        )

        tokens = create_session_tokens(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post(
            "/api/v1/accounts/logout/", {"refresh": tokens["refresh"]}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(User.objects.filter(pk=self.user.pk, is_active=True).exists())
        self.assertTrue(Idea.objects.filter(pk=idea.pk, owner=self.user).exists())
        self.assertTrue(Conversation.objects.filter(pk=conversation.pk, created_by=self.user).exists())
        self.assertTrue(Message.objects.filter(pk=message.pk, conversation=conversation).exists())
        self.assertTrue(Participant.objects.filter(conversation=conversation, user=self.user).exists())
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())

    def test_otp_login_after_logout_returns_the_existing_account(self):
        old_public_id = self.user.public_id
        tokens = create_session_tokens(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        logout = self.client.post(
            "/api/v1/accounts/logout/", {"refresh": tokens["refresh"]}, format="json"
        )
        self.assertEqual(logout.status_code, 200)

        self.client.credentials()
        code = "864209"
        PhoneVerification.objects.create(
            user=self.user,
            phone_number=self.user.phone_number,
            purpose="login",
            code_digest=_phone_digest(code),
            expires_at=timezone.now() + timedelta(minutes=3),
        )
        login = self.client.post(
            "/api/v1/accounts/login/otp/confirm/",
            {"phone_number": self.user.phone_number, "code": code},
            format="json",
        )

        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data["user"]["public_id"], str(old_public_id))
        self.assertEqual(User.objects.filter(phone_number=self.user.phone_number).count(), 1)

    def test_logout_blacklists_refresh_token(self):
        tokens = create_session_tokens(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post("/api/v1/accounts/logout/", {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(
            token__jti=RefreshToken(tokens["refresh"])["jti"]
        ).exists())
    def test_logout_all_blacklists_all_refresh_tokens(self):
        tokens = create_session_tokens(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post("/api/v1/accounts/logout-all/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(
            token__jti=RefreshToken(tokens["refresh"])["jti"]
        ).exists())

    def test_user_can_list_and_revoke_one_session(self):
        tokens = create_session_tokens(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        listing = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data["sessions"]), 1)
        revoked = self.client.post(
            f"/api/v1/accounts/sessions/{tokens['session_id']}/revoke/", {}, format="json"
        )
        self.assertEqual(revoked.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(
            token__jti=RefreshToken(tokens["refresh"])["jti"]
        ).exists())


class OTPPurposeIsolationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="purpose-user", password="Strong-Password-928!",
            phone_number="+989121234567", phone_verified=True)

    def test_phone_verification_code_cannot_log_in(self):
        PhoneVerification.objects.create(user=self.user, phone_number=self.user.phone_number,
            purpose="verification", code_digest=_phone_digest("112233"),
            expires_at=timezone.now()+timedelta(minutes=3))
        response = self.client.post("/api/v1/accounts/login/otp/confirm/",
            {"phone_number": self.user.phone_number, "code": "112233"}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_login_code_cannot_verify_phone(self):
        PhoneVerification.objects.create(user=self.user, phone_number=self.user.phone_number,
            purpose="login", code_digest=_phone_digest("112233"),
            expires_at=timezone.now()+timedelta(minutes=3))
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/phone/verify/",
            {"code": "112233"}, format="json")
        self.assertEqual(response.status_code, 400)


class PlatformAdminAuthenticationTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="primary-platform-admin",
            password="Very-Strong-Admin-Password-928!",
            phone_number="+989121234567",
            phone_verified=True,
        )
        PlatformAdminAccount.objects.create(
            user=self.admin, slot=PlatformAdminAccount.Slot.FIRST,
            display_name="مدیر اصلی اول",
        )

    def test_primary_admin_cannot_use_phone_only_otp_login(self):
        PhoneVerification.objects.create(
            user=self.admin, phone_number=self.admin.phone_number,
            purpose="login", code_digest=_phone_digest("112233"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        response = self.client.post(
            "/api/v1/accounts/login/otp/confirm/",
            {"phone_number": self.admin.phone_number, "code": "112233"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_primary_admin_requires_password_then_sms_code(self):
        from unittest.mock import patch
        with patch("apps.accounts.views.send_verification_code") as send_code:
            first = self.client.post(
                "/api/v1/accounts/platform-admin/login/",
                {"username": self.admin.username, "password": "Very-Strong-Admin-Password-928!"},
                format="json",
            )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(send_code.call_count, 1)
        code = send_code.call_args.args[1]
        second = self.client.post(
            "/api/v1/accounts/platform-admin/login/confirm/",
            {"username": self.admin.username, "code": code},
            format="json",
        )
        self.assertEqual(second.status_code, 200)
        self.assertIn("access", second.data)
        self.assertIn("refresh", second.data)

    def test_wrong_password_does_not_send_sms(self):
        from unittest.mock import patch
        with patch("apps.accounts.views.send_verification_code") as send_code:
            response = self.client.post(
                "/api/v1/accounts/platform-admin/login/",
                {"username": self.admin.username, "password": "wrong-password"},
                format="json",
            )
        self.assertEqual(response.status_code, 200)
        send_code.assert_not_called()


    def test_password_only_jwt_endpoint_rejects_platform_admin(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"username": self.admin.username, "password": "Very-Strong-Admin-Password-928!"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_second_factor_issues_mfa_marked_access_token(self):
        from unittest.mock import patch
        from rest_framework_simplejwt.tokens import AccessToken
        with patch("apps.accounts.views.send_verification_code") as send_code:
            self.client.post(
                "/api/v1/accounts/platform-admin/login/",
                {"username": self.admin.username, "password": "Very-Strong-Admin-Password-928!"},
                format="json",
            )
        code = send_code.call_args.args[1]
        response = self.client.post(
            "/api/v1/accounts/platform-admin/login/confirm/",
            {"username": self.admin.username, "code": code},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        access = AccessToken(response.data["access"])
        self.assertIs(access.get("platform_admin_mfa"), True)


class PlatformAdminIdentityHelperTests(APITestCase):
    def test_ordinary_user_is_not_a_platform_admin(self):
        from .views import _is_platform_admin_user
        user = User.objects.create_user(
            username="ordinary-helper-user",
            password="Strong-Password-928!",
        )
        self.assertFalse(_is_platform_admin_user(user))

    def test_active_primary_admin_uses_canonical_identity_helper(self):
        from .views import _is_platform_admin_user
        admin = User.objects.create_user(
            username="helper-primary-admin",
            password="Strong-Password-928!",
        )
        PlatformAdminAccount.objects.create(
            user=admin,
            slot=PlatformAdminAccount.Slot.FIRST,
            display_name="مدیر اصلی",
        )
        self.assertTrue(_is_platform_admin_user(admin))

    def test_inactive_primary_admin_is_not_recognized(self):
        from .views import _is_platform_admin_user
        admin = User.objects.create_user(
            username="helper-inactive-admin",
            password="Strong-Password-928!",
        )
        PlatformAdminAccount.objects.create(
            user=admin,
            slot=PlatformAdminAccount.Slot.FIRST,
            display_name="مدیر غیرفعال",
            is_active=False,
        )
        self.assertFalse(_is_platform_admin_user(admin))


@override_settings(SMS_BACKEND="console", DEBUG=True)
class OTPSingleUseAndAttemptLockingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="otp-single-use-user",
            password="Strong-Password-928!",
            phone_number="+989121234567",
            phone_verified=True,
        )

    def test_login_otp_is_consumed_and_cannot_be_reused(self):
        code = "135790"
        challenge = PhoneVerification.objects.create(
            user=self.user,
            phone_number=self.user.phone_number,
            purpose="login",
            code_digest=_phone_digest(code),
            expires_at=timezone.now() + timedelta(minutes=3),
        )
        payload = {"phone_number": self.user.phone_number, "code": code}
        first = self.client.post("/api/v1/accounts/login/otp/confirm/", payload, format="json")
        self.assertEqual(first.status_code, 200)
        challenge.refresh_from_db()
        self.assertIsNotNone(challenge.consumed_at)

        second = self.client.post("/api/v1/accounts/login/otp/confirm/", payload, format="json")
        self.assertEqual(second.status_code, 400)

    def test_failed_login_otp_attempt_is_committed(self):
        challenge = PhoneVerification.objects.create(
            user=self.user,
            phone_number=self.user.phone_number,
            purpose="login",
            code_digest=_phone_digest("135790"),
            expires_at=timezone.now() + timedelta(minutes=3),
        )
        response = self.client.post(
            "/api/v1/accounts/login/otp/confirm/",
            {"phone_number": self.user.phone_number, "code": "000000"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        challenge.refresh_from_db()
        self.assertEqual(challenge.attempts, 1)
        self.assertIsNone(challenge.consumed_at)

    def test_phone_verification_code_is_consumed_and_cannot_be_reused(self):
        self.client.force_authenticate(self.user)
        code = "246802"
        challenge = PhoneVerification.objects.create(
            user=self.user,
            phone_number=self.user.phone_number,
            purpose="verification",
            code_digest=_phone_digest(code),
            expires_at=timezone.now() + timedelta(minutes=3),
        )
        payload = {"code": code}
        first = self.client.post("/api/v1/accounts/phone/verify/", payload, format="json")
        self.assertEqual(first.status_code, 200)
        challenge.refresh_from_db()
        self.assertIsNotNone(challenge.consumed_at)

        second = self.client.post("/api/v1/accounts/phone/verify/", payload, format="json")
        self.assertEqual(second.status_code, 400)
