from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from .models import PhoneVerification, UserSession
from .token_views import create_session_tokens
from .views import _phone_digest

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
    def test_logout_blacklists_refresh_token(self):
        tokens = create_session_tokens(self.user)
        refresh = RefreshToken(tokens["refresh"])
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.post("/api/v1/accounts/logout/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())
    def test_logout_all_blacklists_all_refresh_tokens(self):
        tokens = create_session_tokens(self.user)
        refresh = RefreshToken(tokens["refresh"])
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/logout-all/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())

    def test_user_can_list_and_revoke_one_session(self):
        tokens = create_session_tokens(self.user)
        refresh = RefreshToken(tokens["refresh"])
        self.client.force_authenticate(self.user)
        listing = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data["sessions"]), 1)
        revoked = self.client.post(f"/api/v1/accounts/sessions/{tokens['session_id']}/revoke/", {}, format="json")
        self.assertEqual(revoked.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())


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


class SessionSecurityBoundaryTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="session-owner", password="Strong-Password-928!")
        self.other = User.objects.create_user(username="session-other", password="Strong-Password-928!")
        self.owner_tokens = create_session_tokens(self.owner)
        self.other_tokens = create_session_tokens(self.other)
        self.owner_refresh = RefreshToken(self.owner_tokens["refresh"])
        self.other_refresh = RefreshToken(self.other_tokens["refresh"])
        self.owner_session = UserSession.objects.get(id=self.owner_tokens["session_id"])
        self.other_session = UserSession.objects.get(id=self.other_tokens["session_id"])

    def test_user_cannot_revoke_another_users_session(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/accounts/sessions/{self.other_session.id}/revoke/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.other_session.revoked_at)

    def test_revoked_session_is_not_listed(self):
        self.owner_session.revoked_at = timezone.now()
        self.owner_session.save(update_fields=["revoked_at"])
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["sessions"], [])

    def test_expired_session_is_not_listed(self):
        self.owner_session.expires_at = timezone.now() - timedelta(seconds=1)
        self.owner_session.save(update_fields=["expires_at"])
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["sessions"], [])

    def test_already_revoked_session_cannot_be_revoked_again(self):
        self.owner_session.revoked_at = timezone.now()
        self.owner_session.save(update_fields=["revoked_at"])
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/accounts/sessions/{self.owner_session.id}/revoke/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_revoked_access_token_is_rejected_immediately(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.owner_tokens['access']}")
        active_response = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(active_response.status_code, 200)
        self.owner_session.revoked_at = timezone.now()
        self.owner_session.save(update_fields=["revoked_at"])
        revoked_response = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(revoked_response.status_code, 401)

    def test_revoked_refresh_token_cannot_be_rotated(self):
        self.owner_session.revoked_at = timezone.now()
        self.owner_session.save(update_fields=["revoked_at"])
        response = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": self.owner_tokens["refresh"]},
            format="json",
        )
        self.assertEqual(response.status_code, 401)
