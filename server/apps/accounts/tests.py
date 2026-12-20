from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from .models import PhoneVerification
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
        refresh = RefreshToken.for_user(self.user)
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/logout/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())
    def test_logout_all_blacklists_all_refresh_tokens(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/logout-all/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())

    def test_user_can_list_and_revoke_one_session(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.force_authenticate(self.user)
        listing = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data["sessions"]), 1)
        revoked = self.client.post(f"/api/v1/accounts/sessions/{refresh['jti']}/revoke/", {}, format="json")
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


class SecurityEventHistoryTests(APITestCase):
    def setUp(self):
        from .models import SecurityAuditEvent
        self.user = User.objects.create_user(username="audit-owner", password="Strong-Password-928!")
        self.other_user = User.objects.create_user(username="audit-other", password="Strong-Password-928!")
        SecurityAuditEvent.objects.create(
            user=self.user,
            event_type=SecurityAuditEvent.EventType.LOGOUT,
            ip_address="192.0.2.10",
            user_agent="Test browser",
        )
        SecurityAuditEvent.objects.create(
            user=self.other_user,
            event_type=SecurityAuditEvent.EventType.PASSWORD_RESET,
            ip_address="192.0.2.20",
            user_agent="Other browser",
        )

    def test_user_sees_only_own_security_events(self):
        self.client.force_authenticate(self.user)
        response = self.client.get("/api/v1/accounts/security/events/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["events"]), 1)
        self.assertEqual(response.data["events"][0]["ip_address"], "192.0.2.10")

    def test_anonymous_user_cannot_read_security_events(self):
        response = self.client.get("/api/v1/accounts/security/events/")
        self.assertEqual(response.status_code, 401)


class PasswordLoginAuditTests(APITestCase):
    def setUp(self):
        from .models import SecurityAuditEvent
        self.user = User.objects.create_user(
            username="password-audit-user",
            password="Correct-Strong-Password-928!",
        )

    def test_successful_password_login_is_audited(self):
        from .models import SecurityAuditEvent
        response = self.client.post("/api/v1/auth/token/", {
            "username": "password-audit-user",
            "password": "Correct-Strong-Password-928!",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        event = SecurityAuditEvent.objects.get(
            user=self.user,
            event_type=SecurityAuditEvent.EventType.PASSWORD_LOGIN,
        )
        self.assertTrue(event.success)

    def test_failed_password_login_is_audited_without_raw_identifier(self):
        from .models import SecurityAuditEvent
        response = self.client.post("/api/v1/auth/token/", {
            "username": "password-audit-user",
            "password": "Wrong-Password-928!",
        }, format="json")
        self.assertEqual(response.status_code, 401)
        event = SecurityAuditEvent.objects.get(
            event_type=SecurityAuditEvent.EventType.LOGIN_FAILED,
        )
        self.assertFalse(event.success)
        self.assertIsNone(event.user)
        self.assertIn("identifier_fingerprint", event.details)
        self.assertNotIn("password-audit-user", str(event.details))
        self.assertNotIn("Wrong-Password-928!", str(event.details))


class AccountSessionMetadataTests(APITestCase):
    def setUp(self):
        from .models import AccountSession
        self.AccountSession = AccountSession
        self.user = User.objects.create_user(
            username="session-metadata-user",
            password="Correct-Strong-Password-928!",
        )

    def test_password_login_records_device_metadata_without_token_storage(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-metadata-user", "password": "Correct-Strong-Password-928!"},
            format="json",
            HTTP_USER_AGENT="TestBrowser/1.0",
        )
        self.assertEqual(response.status_code, 200)
        session = self.AccountSession.objects.get(user=self.user)
        self.assertEqual(session.user_agent, "TestBrowser/1.0")
        self.assertEqual(session.ip_address, "127.0.0.1")
        self.assertTrue(session.refresh_jti)
        self.assertNotIn(response.data["refresh"], str(session.__dict__))

    def test_refresh_rotation_updates_existing_session_metadata(self):
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-metadata-user", "password": "Correct-Strong-Password-928!"},
            format="json",
            HTTP_USER_AGENT="InitialBrowser/1.0",
        )
        self.assertEqual(login.status_code, 200)
        original = self.AccountSession.objects.get(user=self.user)
        original_jti = original.refresh_jti

        refreshed = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
            HTTP_USER_AGENT="UpdatedBrowser/2.0",
        )
        self.assertEqual(refreshed.status_code, 200)
        original.refresh_from_db()
        self.assertNotEqual(original.refresh_jti, original_jti)
        self.assertEqual(original.user_agent, "UpdatedBrowser/2.0")
        self.assertEqual(self.AccountSession.objects.filter(user=self.user).count(), 1)
        self.assertEqual(original.refresh_jti, self.AccountSession.objects.get(user=self.user).refresh_jti)
