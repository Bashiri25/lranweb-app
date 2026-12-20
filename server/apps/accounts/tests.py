from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import models
from django.core import mail
from django.test import override_settings, RequestFactory
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from .models import GoogleIdentity, LoginOTPAttemptState, PhoneVerification, UserConnection, SecurityAuditEvent, UserDevice, UserSession, UserRating, UserRatingReport, UserRatingReportAppeal, UserRatingModerationAudit, PasswordLoginAttemptState
from .views import _phone_digest
from .audit import record_security_event

from apps.commercial.models import PlatformManagerAccount
from apps.notifications.models import Notification

User = get_user_model()


class SessionOwnershipSecurityTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="session-owner", password="Strong-Password-928!")
        self.other = User.objects.create_user(username="session-other", password="Strong-Password-928!")

    def test_user_cannot_revoke_another_users_session(self):
        foreign_refresh = RefreshToken.for_user(self.other)
        self.client.force_authenticate(self.user)
        response = self.client.post(
            f"/api/v1/accounts/sessions/{foreign_refresh['jti']}/revoke/", {}, format="json"
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(BlacklistedToken.objects.filter(token__jti=foreign_refresh["jti"]).exists())

    def test_revoked_session_is_not_listed_or_relogged_as_revoked(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.force_authenticate(self.user)
        first = self.client.post(
            f"/api/v1/accounts/sessions/{refresh['jti']}/revoke/", {}, format="json"
        )
        self.assertEqual(first.status_code, 200)
        event_count = SecurityAuditEvent.objects.filter(
            user=self.user, event_type=SecurityAuditEvent.EventType.SESSION_REVOKED
        ).count()
        second = self.client.post(
            f"/api/v1/accounts/sessions/{refresh['jti']}/revoke/", {}, format="json"
        )
        self.assertEqual(second.status_code, 404)
        self.assertEqual(SecurityAuditEvent.objects.filter(
            user=self.user, event_type=SecurityAuditEvent.EventType.SESSION_REVOKED
        ).count(), event_count)
        listing = self.client.get("/api/v1/accounts/sessions/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["sessions"], [])


class SecurityAuditImmutabilityTests(APITestCase):
    def test_security_audit_events_cannot_be_updated_or_deleted(self):
        user = User.objects.create_user(username="audit-immutable-user", password="Strong-Password-928!")
        event = SecurityAuditEvent.objects.create(
            user=user,
            event_type=SecurityAuditEvent.EventType.GOOGLE_LOGIN,
            success=True,
            details={"provider": "google"},
        )
        with self.assertRaises(ValueError):
            event.save()
        with self.assertRaises(ValueError):
            event.delete()
        with self.assertRaises(ValueError):
            SecurityAuditEvent.objects.filter(pk=event.pk).update(success=False)
        with self.assertRaises(ValueError):
            SecurityAuditEvent.objects.filter(pk=event.pk).delete()
        with self.assertRaises(ValueError):
            SecurityAuditEvent.objects.bulk_create([
                SecurityAuditEvent(user=user, event_type=SecurityAuditEvent.EventType.LOGOUT)
            ])


class GoogleLoginTests(APITestCase):
    @patch("apps.accounts.views._verify_google_id_token")
    def test_google_login_creates_account_and_returns_jwt_tokens(self, verify):
        verify.return_value = {
            "sub": "google-subject-001", "email": "new-google@example.com",
            "email_verified": True, "name": "Google User",
        }
        response = self.client.post("/api/v1/accounts/login/google/", {
            "id_token": "verified-google-token",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        user = User.objects.get(email="new-google@example.com")
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.google_identity.subject, "google-subject-001")
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=user, event_type=SecurityAuditEvent.EventType.GOOGLE_LOGIN, success=True
        ).exists())

    @patch("apps.accounts.views._verify_google_id_token")
    def test_google_login_uses_previously_linked_account(self, verify):
        user = User.objects.create_user(
            username="google-existing-user", email="linked-google@example.com",
            password="Strong-Password-928!",
        )
        GoogleIdentity.objects.create(
            user=user, subject="google-subject-linked", email="linked-google@example.com"
        )
        verify.return_value = {
            "sub": "google-subject-linked", "email": "linked-google@example.com",
            "email_verified": True, "name": "Linked User",
        }
        response = self.client.post("/api/v1/accounts/login/google/", {
            "id_token": "verified-google-token",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(User.objects.count(), 1)
        self.assertIn("access", response.data)

    @patch("apps.accounts.views._verify_google_id_token")
    def test_google_login_does_not_silently_link_existing_password_account(self, verify):
        existing = User.objects.create_user(
            username="existing-password-user", email="existing@example.com",
            password="Strong-Password-928!",
        )
        verify.return_value = {
            "sub": "google-subject-002", "email": "existing@example.com",
            "email_verified": True, "name": "Existing User",
        }
        response = self.client.post("/api/v1/accounts/login/google/", {
            "id_token": "verified-google-token",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(GoogleIdentity.objects.filter(user=existing).exists())

    @patch("apps.accounts.views._verify_google_id_token")
    def test_authenticated_user_can_link_google_when_verified_email_matches(self, verify):
        user = User.objects.create_user(
            username="google-link-user", email="link@example.com",
            password="Strong-Password-928!",
        )
        verify.return_value = {
            "sub": "google-subject-003", "email": "link@example.com",
            "email_verified": True, "name": "Link User",
        }
        self.client.force_authenticate(user)
        response = self.client.post("/api/v1/accounts/login/google/link/", {
            "id_token": "verified-google-token",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(user.google_identity.subject, "google-subject-003")
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=user, event_type=SecurityAuditEvent.EventType.GOOGLE_LINKED, success=True
        ).exists())


@override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"password_login": "2/minute"}})
class PasswordLoginThrottleTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def test_password_login_is_rate_limited_by_ip(self):
        url = "/api/v1/auth/token/"
        payload = {"username": "unknown-account", "password": "Wrong-Password-928!"}
        first = self.client.post(url, payload, format="json")
        second = self.client.post(url, payload, format="json")
        third = self.client.post(url, payload, format="json")
        self.assertEqual(first.status_code, 401)
        self.assertEqual(second.status_code, 401)
        self.assertEqual(third.status_code, 429)


    def test_valid_password_login_still_issues_tokens(self):
        user = User.objects.create_user(
            username="password-login-user",
            password="Strong-Password-928!",
        )
        response = self.client.post("/api/v1/auth/token/", {
            "username": user.username,
            "password": "Strong-Password-928!",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)


class SecurityAuditTests(APITestCase):
    def test_audit_uses_remote_addr_not_untrusted_forwarded_header(self):
        request = RequestFactory().post("/login/")
        request.META["REMOTE_ADDR"] = "192.0.2.10"
        request.META["HTTP_X_FORWARDED_FOR"] = "203.0.113.99"
        request.user = User.objects.create_user(username="audit-user", password="Strong-Password-928!")
        record_security_event(request, SecurityAuditEvent.EventType.OTP_LOGIN)
        event = SecurityAuditEvent.objects.get(user=request.user)
        self.assertEqual(event.ip_address, "192.0.2.10")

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
    def test_duplicate_email_does_not_issue_ambiguous_reset_links(self):
        User.objects.create_user(username="reset-user-two", email="RESET@example.test",
                                  password="Another-Strong-Password-928!")
        response = self.client.post("/api/v1/accounts/password/reset/",
            {"email": "reset@example.test"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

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
        # The endpoint throttle is shared by requests in this test client.
        # Clear the test cache so the second request reaches token validation.
        from django.core.cache import cache
        cache.clear()
        reused = self.client.post("/api/v1/accounts/password/reset/confirm/", {
            "uid": uid, "token": token, "new_password": "Another-Strong-Password-928!"
        }, format="json")
        self.assertEqual(reused.status_code, 400)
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
    def test_resending_phone_code_invalidates_previous_challenge(self):
        previous = PhoneVerification.objects.create(
            user=self.user, phone_number="+989121234567",
            code_digest=_phone_digest("123456"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        with self.assertLogs("apps.accounts.sms", level="WARNING"):
            response = self.client.post("/api/v1/accounts/phone/send-code/",
                {"phone_number": "+989121234567"}, format="json")
        self.assertEqual(response.status_code, 200)
        previous.refresh_from_db()
        self.assertIsNotNone(previous.consumed_at)
    def test_correct_code_verifies_the_phone_stored_with_challenge(self):
        code = "123456"
        PhoneVerification.objects.create(user=self.user, phone_number="+989121234567",
            code_digest=_phone_digest(code), expires_at=timezone.now()+timedelta(minutes=3))
        response = self.client.post("/api/v1/accounts/phone/verify/", {"code": code}, format="json")
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.phone_verified)
        self.assertEqual(self.user.phone_number, "+989121234567")
    def test_phone_verification_challenge_cannot_be_reused(self):
        PhoneVerification.objects.create(
            user=self.user, phone_number="+989121234567",
            code_digest=_phone_digest("123456"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        first = self.client.post("/api/v1/accounts/phone/verify/", {"code": "123456"}, format="json")
        second = self.client.post("/api/v1/accounts/phone/verify/", {"code": "123456"}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)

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

@override_settings(SMS_BACKEND="console", DEBUG=True, REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"login_otp_verify": "100/hour", "login_otp_request": "100/hour"}})
class LoginAndLogoutTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="otp-login", password="Strong-Password-928!",
            phone_number="+989121234567", phone_verified=True)
    def test_resending_login_code_invalidates_previous_only_after_success(self):
        previous = PhoneVerification.objects.create(
            user=self.user, phone_number=self.user.phone_number, purpose="login",
            code_digest=_phone_digest("246810"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        with patch("apps.accounts.views.send_verification_code"):
            response = self.client.post("/api/v1/accounts/login/otp/request/",
                {"phone_number": self.user.phone_number}, format="json")
        self.assertEqual(response.status_code, 200)
        previous.refresh_from_db()
        self.assertIsNotNone(previous.consumed_at)
        self.assertEqual(PhoneVerification.objects.filter(
            user=self.user, purpose="login", consumed_at__isnull=True).count(), 1)

    def test_failed_login_sms_keeps_previous_code_valid(self):
        previous = PhoneVerification.objects.create(
            user=self.user, phone_number=self.user.phone_number, purpose="login",
            code_digest=_phone_digest("246810"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        with patch("apps.accounts.views.send_verification_code", side_effect=RuntimeError("SMS unavailable")):
            with self.assertRaises(RuntimeError):
                self.client.post("/api/v1/accounts/login/otp/request/",
                    {"phone_number": self.user.phone_number}, format="json")
        previous.refresh_from_db()
        self.assertIsNone(previous.consumed_at)
        self.assertEqual(PhoneVerification.objects.filter(user=self.user, purpose="login").count(), 1)

    def test_login_otp_returns_jwt_tokens(self):
        code = "246810"
        PhoneVerification.objects.create(user=self.user, phone_number=self.user.phone_number,
            purpose="login", code_digest=_phone_digest(code), expires_at=timezone.now()+timedelta(minutes=3))
        response = self.client.post("/api/v1/accounts/login/otp/confirm/",
            {"phone_number": self.user.phone_number, "code": code}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
    def test_wrong_login_code_persists_attempt_count(self):
        PhoneVerification.objects.create(
            user=self.user, phone_number=self.user.phone_number, purpose="login",
            code_digest=_phone_digest("246810"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        response = self.client.post("/api/v1/accounts/login/otp/confirm/", {
            "phone_number": self.user.phone_number, "code": "000000",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(PhoneVerification.objects.get(user=self.user, purpose="login").attempts, 1)
        failed_event = SecurityAuditEvent.objects.get(
            user=self.user, event_type=SecurityAuditEvent.EventType.OTP_LOGIN_FAILED
        )
        self.assertFalse(failed_event.success)
        self.assertEqual(failed_event.details["failed_attempts"], 1)
        self.assertNotIn("code", failed_event.details)

    def test_five_wrong_attempts_start_a_two_minute_cooldown_and_consume_code(self):
        challenge = PhoneVerification.objects.create(
            user=self.user, phone_number=self.user.phone_number, purpose="login",
            code_digest=_phone_digest("246810"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        for attempt in range(5):
            response = self.client.post("/api/v1/accounts/login/otp/confirm/", {
                "phone_number": self.user.phone_number, "code": "000000",
            }, format="json")
            self.assertEqual(response.status_code, 429 if attempt == 4 else 400)
        challenge.refresh_from_db()
        self.assertEqual(challenge.attempts, 5)
        self.assertIsNotNone(challenge.consumed_at)
        request = self.client.post("/api/v1/accounts/login/otp/request/", {
            "phone_number": self.user.phone_number,
        }, format="json")
        self.assertEqual(request.status_code, 429)
        self.assertIn("۲ دقیقه", request.data["detail"])
        self.assertGreater(int(request["Retry-After"]), 0)
        events = SecurityAuditEvent.objects.filter(
            user=self.user, event_type=SecurityAuditEvent.EventType.OTP_LOGIN_FAILED
        )
        self.assertEqual(events.count(), 5)
        lockout_event = events.order_by("-created_at").first()
        self.assertEqual(lockout_event.details["cooldown_minutes"], 2)

    def test_lockout_duration_escalates_and_success_resets_the_sequence(self):
        state, _ = LoginOTPAttemptState.objects.get_or_create(user=self.user)
        for expected_minutes in (2, 5, 15):
            PhoneVerification.objects.create(
                user=self.user, phone_number=self.user.phone_number, purpose="login",
                code_digest=_phone_digest("246810"),
                expires_at=timezone.now()+timedelta(minutes=10),
            )
            for _ in range(5):
                response = self.client.post("/api/v1/accounts/login/otp/confirm/", {
                    "phone_number": self.user.phone_number, "code": "000000",
                }, format="json")
            self.assertEqual(response.status_code, 429)
            state.refresh_from_db()
            self.assertGreaterEqual(
                (state.locked_until - timezone.now()).total_seconds(),
                expected_minutes * 60 - 2,
            )
            state.locked_until = timezone.now() - timedelta(seconds=1)
            state.save(update_fields=["locked_until"])

        PhoneVerification.objects.create(
            user=self.user, phone_number=self.user.phone_number, purpose="login",
            code_digest=_phone_digest("246810"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        success = self.client.post("/api/v1/accounts/login/otp/confirm/", {
            "phone_number": self.user.phone_number, "code": "246810",
        }, format="json")
        self.assertEqual(success.status_code, 200)
        state.refresh_from_db()
        self.assertEqual(state.failed_attempts, 0)
        self.assertEqual(state.consecutive_lockouts, 0)
        self.assertIsNone(state.locked_until)

    def test_fresh_code_can_be_requested_after_cooldown_expires(self):
        LoginOTPAttemptState.objects.create(
            user=self.user, consecutive_lockouts=1,
            locked_until=timezone.now()-timedelta(seconds=1),
        )
        generated_codes = []
        with patch("apps.accounts.views.send_verification_code",
                   side_effect=lambda phone, code: generated_codes.append(code)):
            requested = self.client.post("/api/v1/accounts/login/otp/request/", {
                "phone_number": self.user.phone_number,
            }, format="json")
        self.assertEqual(requested.status_code, 200)
        self.assertEqual(len(generated_codes), 1)

    def test_wrong_attempts_are_counted_across_different_otp_codes(self):
        for index in range(4):
            challenge = PhoneVerification.objects.create(
                user=self.user, phone_number=self.user.phone_number, purpose="login",
                code_digest=_phone_digest(f"{index + 100000}"),
                expires_at=timezone.now()+timedelta(minutes=3),
            )
            response = self.client.post("/api/v1/accounts/login/otp/confirm/", {
                "phone_number": self.user.phone_number, "code": "000000",
            }, format="json")
            self.assertEqual(response.status_code, 400)
            challenge.refresh_from_db()
            self.assertEqual(challenge.attempts, 1)
        state = LoginOTPAttemptState.objects.get(user=self.user)
        self.assertEqual(state.failed_attempts, 4)
        final_challenge = PhoneVerification.objects.create(
            user=self.user, phone_number=self.user.phone_number, purpose="login",
            code_digest=_phone_digest("246810"),
            expires_at=timezone.now()+timedelta(minutes=3),
        )
        final = self.client.post("/api/v1/accounts/login/otp/confirm/", {
            "phone_number": self.user.phone_number, "code": "000000",
        }, format="json")
        self.assertEqual(final.status_code, 429)
        final_challenge.refresh_from_db()
        self.assertIsNotNone(final_challenge.consumed_at)

    def test_logout_blacklists_refresh_token(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/logout/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=refresh["jti"]).exists())

    def test_logout_invalidates_current_access_token_immediately(self):
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-owner", "password": "Strong-Password-928!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.data)
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/v1/accounts/logout/", {"refresh": login.data["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        protected = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(protected.status_code, 401)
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

    def test_revoking_one_login_session_invalidates_its_access_token_immediately(self):
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-owner", "password": "Strong-Password-928!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.data)
        refresh = RefreshToken(login.data["refresh"])
        self.assertTrue(UserSession.objects.filter(
            user=self.user, session_id=refresh["session_id"], is_active=True
        ).exists())
        self.client.force_authenticate(self.user)
        revoked = self.client.post(
            f"/api/v1/accounts/sessions/{refresh['jti']}/revoke/", {}, format="json"
        )
        self.assertEqual(revoked.status_code, 200, revoked.data)
        self.assertFalse(UserSession.objects.filter(
            user=self.user, session_id=refresh["session_id"], is_active=True
        ).exists())
        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        protected = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(protected.status_code, 401)

    def test_legacy_refresh_without_server_session_is_rejected(self):
        legacy_refresh = RefreshToken.for_user(self.user)
        response = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": str(legacy_refresh)},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_logout_all_invalidates_refresh_and_access_tokens(self):
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-owner", "password": "Strong-Password-928!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        logout_all = self.client.post("/api/v1/accounts/logout-all/", {}, format="json")
        self.assertEqual(logout_all.status_code, 200, logout_all.data)
        refresh_attempt = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_attempt.status_code, 401)
        protected = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(protected.status_code, 401)

    def test_invalid_refresh_token_returns_401_not_server_error(self):
        response = self.client.post(
            "/api/v1/auth/token/refresh/", {"refresh": "not-a-valid-refresh-token"}, format="json"
        )
        self.assertEqual(response.status_code, 401)

    def test_refresh_rotates_only_while_session_is_active(self):
        login = self.client.post(
            "/api/v1/auth/token/",
            {"username": "session-owner", "password": "Strong-Password-928!"},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.data)
        original = RefreshToken(login.data["refresh"])
        rotated = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(rotated.status_code, 200, rotated.data)
        rotated_token = RefreshToken(rotated.data["refresh"])
        self.assertEqual(rotated_token["session_id"], original["session_id"])
        self.assertEqual(rotated_token["session_version"], self.user.auth_token_version)

        self.client.force_authenticate(self.user)
        revoke = self.client.post(
            f"/api/v1/accounts/sessions/{rotated_token['jti']}/revoke/", {}, format="json"
        )
        self.assertEqual(revoke.status_code, 200, revoke.data)
        self.client.force_authenticate(user=None)
        denied = self.client.post(
            "/api/v1/auth/token/refresh/",
            {"refresh": rotated.data["refresh"]},
            format="json",
        )
        self.assertEqual(denied.status_code, 401)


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


class ProfessionalProfileAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="profile-owner", password="Strong-Password-928!",
            display_name="صاحب پروفایل", headline="توسعه‌دهنده نرم‌افزار",
            bio="علاقه‌مند به ساخت محصولات دیجیتال", skills="Python، Django",
            city="کرج",
        )
        self.viewer = User.objects.create_user(
            username="profile-viewer", password="Strong-Password-928!",
        )

    def test_owner_can_update_professional_profile_fields(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch("/api/v1/accounts/me/", {
            "headline": "مهندس نرم‌افزار",
            "bio": "ساخت سامانه‌های مقیاس‌پذیر",
            "skills": "Python، Django، PostgreSQL",
            "profile_visibility": "public",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.headline, "مهندس نرم‌افزار")
        self.assertEqual(self.owner.skills, "Python، Django، PostgreSQL")

    def test_public_profile_returns_only_safe_profile_fields(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.get(f"/api/v1/accounts/profiles/{self.owner.public_id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["display_name"], "صاحب پروفایل")
        self.assertEqual(response.data["headline"], "توسعه‌دهنده نرم‌افزار")
        self.assertNotIn("email", response.data)
        self.assertNotIn("phone_number", response.data)
        self.assertNotIn("password", response.data)

    def test_private_profile_is_not_disclosed_to_other_members(self):
        self.owner.profile_visibility = User.ProfileVisibility.PRIVATE
        self.owner.save(update_fields=["profile_visibility"])
        self.client.force_authenticate(self.viewer)
        response = self.client.get(f"/api/v1/accounts/profiles/{self.owner.public_id}/")
        self.assertEqual(response.status_code, 404)
        self.assertNotIn("headline", response.data)

    def test_owner_can_view_own_private_profile(self):
        self.owner.profile_visibility = User.ProfileVisibility.PRIVATE
        self.owner.save(update_fields=["profile_visibility"])
        self.client.force_authenticate(self.owner)
        response = self.client.get(f"/api/v1/accounts/profiles/{self.owner.public_id}/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_me"])

    def test_followers_only_profile_is_hidden_until_relationships_exist(self):
        self.owner.profile_visibility = User.ProfileVisibility.FOLLOWERS
        self.owner.save(update_fields=["profile_visibility"])
        self.client.force_authenticate(self.viewer)
        response = self.client.get(f"/api/v1/accounts/profiles/{self.owner.public_id}/")
        self.assertEqual(response.status_code, 404)


class UserConnectionAPITests(APITestCase):
    def setUp(self):
        self.sender = User.objects.create_user(username="connection-sender", password="Strong-Password-928!")
        self.receiver = User.objects.create_user(
            username="connection-receiver", password="Strong-Password-928!",
            profile_visibility=User.ProfileVisibility.FOLLOWERS,
            headline="طراح محصول",
        )

    def test_user_can_send_and_recipient_can_accept_connection_request(self):
        self.client.force_authenticate(self.sender)
        sent = self.client.post("/api/v1/accounts/connections/", {
            "user_id": str(self.receiver.public_id),
        }, format="json")
        self.assertEqual(sent.status_code, 201)
        self.client.force_authenticate(self.receiver)
        listing = self.client.get("/api/v1/accounts/connections/")
        self.assertEqual(len(listing.data["incoming"]), 1)
        accepted = self.client.post(
            f"/api/v1/accounts/connections/{sent.data['public_id']}/respond/",
            {"decision": "accept"}, format="json",
        )
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(accepted.data["status"], UserConnection.Status.ACCEPTED)

    def test_rejected_request_can_be_sent_again(self):
        connection = UserConnection.objects.create(
            requester=self.sender, recipient=self.receiver,
            status=UserConnection.Status.PENDING,
        )
        self.client.force_authenticate(self.receiver)
        rejected = self.client.post(
            f"/api/v1/accounts/connections/{connection.public_id}/respond/",
            {"decision": "reject"}, format="json",
        )
        self.assertEqual(rejected.status_code, 200)
        self.client.force_authenticate(self.sender)
        resent = self.client.post("/api/v1/accounts/connections/", {
            "user_id": str(self.receiver.public_id),
        }, format="json")
        self.assertEqual(resent.status_code, 201)
        connection.refresh_from_db()
        self.assertEqual(connection.status, UserConnection.Status.PENDING)
        self.assertIsNone(connection.responded_at)

    def test_recipient_cannot_delete_pending_request(self):
        connection = UserConnection.objects.create(
            requester=self.sender, recipient=self.receiver,
        )
        self.client.force_authenticate(self.receiver)
        response = self.client.delete(
            f"/api/v1/accounts/connections/{connection.public_id}/",
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(UserConnection.objects.filter(pk=connection.pk).exists())

    def test_reverse_accepted_connection_prevents_duplicate_request(self):
        UserConnection.objects.create(
            requester=self.receiver, recipient=self.sender,
            status=UserConnection.Status.ACCEPTED,
        )
        self.client.force_authenticate(self.sender)
        response = self.client.post("/api/v1/accounts/connections/", {
            "user_id": str(self.receiver.public_id),
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            UserConnection.objects.filter(
                models.Q(requester=self.sender, recipient=self.receiver) |
                models.Q(requester=self.receiver, recipient=self.sender)
            ).count(),
            1,
        )

    def test_only_recipient_can_respond_to_pending_request(self):
        connection = UserConnection.objects.create(requester=self.sender, recipient=self.receiver)
        self.client.force_authenticate(self.sender)
        response = self.client.post(
            f"/api/v1/accounts/connections/{connection.public_id}/respond/",
            {"decision": "accept"}, format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_duplicate_pending_request_is_rejected(self):
        UserConnection.objects.create(requester=self.sender, recipient=self.receiver)
        self.client.force_authenticate(self.sender)
        response = self.client.post("/api/v1/accounts/connections/", {
            "user_id": str(self.receiver.public_id),
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_accepted_connection_can_view_followers_only_profile(self):
        connection = UserConnection.objects.create(
            requester=self.sender, recipient=self.receiver,
            status=UserConnection.Status.ACCEPTED,
        )
        self.client.force_authenticate(self.sender)
        response = self.client.get(f"/api/v1/accounts/profiles/{self.receiver.public_id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["headline"], "طراح محصول")

    def test_connection_can_be_removed_by_either_party_after_acceptance(self):
        connection = UserConnection.objects.create(
            requester=self.sender, recipient=self.receiver,
            status=UserConnection.Status.ACCEPTED,
        )
        self.client.force_authenticate(self.receiver)
        response = self.client.delete(f"/api/v1/accounts/connections/{connection.public_id}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(UserConnection.objects.filter(pk=connection.pk).exists())


class LoginDeviceTrackingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="device-owner", password="Strong-Password-928!")

    def test_first_login_from_device_creates_record_and_security_notification(self):
        response = self.client.post(
            "/api/v1/auth/token/",
            {"username": "device-owner", "password": "Strong-Password-928!"},
            format="json",
            HTTP_X_DEVICE_ID="d2719a21-4c8b-4e31-b1a4-b3f9c31ac900",
            HTTP_X_DEVICE_NAME="گوشی شخصی",
            HTTP_USER_AGENT="Test Browser",
        )
        self.assertEqual(response.status_code, 200, response.data)
        device = UserDevice.objects.get(user=self.user)
        self.assertEqual(device.device_name, "گوشی شخصی")
        self.assertEqual(device.user_agent, "Test Browser")
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=self.user, event_type=SecurityAuditEvent.EventType.NEW_DEVICE_LOGIN
        ).exists())
        from apps.notifications.models import Notification
        self.assertEqual(Notification.objects.filter(
            recipient=self.user, target_type="security_device"
        ).count(), 1)
        from rest_framework_simplejwt.tokens import AccessToken
        access = AccessToken(response.data["access"])
        self.assertEqual(access["device_id"], str(device.device_id))

    def test_repeat_login_from_same_device_does_not_duplicate_alert(self):
        headers = {"HTTP_X_DEVICE_ID": "d2719a21-4c8b-4e31-b1a4-b3f9c31ac900"}
        for _ in range(2):
            response = self.client.post(
                "/api/v1/auth/token/",
                {"username": "device-owner", "password": "Strong-Password-928!"},
                format="json", **headers,
            )
            self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(UserDevice.objects.filter(user=self.user).count(), 1)
        self.assertEqual(SecurityAuditEvent.objects.filter(
            user=self.user, event_type=SecurityAuditEvent.EventType.NEW_DEVICE_LOGIN
        ).count(), 1)

    def test_revoking_device_disables_it_and_blacklists_its_refresh_token(self):
        from rest_framework_simplejwt.tokens import RefreshToken
        device = UserDevice.objects.create(
            user=self.user, device_id="d2719a21-4c8b-4e31-b1a4-b3f9c31ac900",
            device_name="لپ‌تاپ",
        )
        refresh = RefreshToken.for_user(self.user)
        refresh["device_id"] = str(device.device_id)
        refresh_str = str(refresh)
        access_str = str(refresh.access_token)
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
        outstanding = OutstandingToken.objects.get(jti=refresh["jti"])
        outstanding.token = refresh_str
        outstanding.save(update_fields=["token"])
        self.client.force_authenticate(self.user)
        response = self.client.post(
            f"/api/v1/accounts/devices/{device.public_id}/revoke/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        device.refresh_from_db()
        self.assertFalse(device.is_active)
        self.assertTrue(BlacklistedToken.objects.filter(token=outstanding).exists())
        self.assertEqual(response.data["revoked_sessions"], 1)

        # Existing access tokens from a revoked device must also stop working immediately.
        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_str}")
        protected = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(protected.status_code, 401)

    def test_device_list_is_private_to_authenticated_owner(self):
        UserDevice.objects.create(
            user=self.user, device_id="d2719a21-4c8b-4e31-b1a4-b3f9c31ac900",
            device_name="لپ‌تاپ",
        )
        other = User.objects.create_user(username="device-other", password="Strong-Password-928!")
        self.client.force_authenticate(other)
        response = self.client.get("/api/v1/accounts/devices/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["devices"], [])


class PasswordChangeSecurityTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="password-change-user", password="Strong-Password-928!"
        )

    def test_password_change_revokes_sessions_devices_and_notifies_user(self):
        from rest_framework_simplejwt.tokens import RefreshToken
        from apps.notifications.models import Notification
        device = UserDevice.objects.create(
            user=self.user, device_id="d2719a21-4c8b-4e31-b1a4-b3f9c31ac900",
            device_name="گوشی",
        )
        refresh = RefreshToken.for_user(self.user)
        # Deliberately omit device_id: this assertion isolates session-version revocation.
        refresh["session_version"] = self.user.auth_token_version
        access_str = str(refresh.access_token)
        outstanding = OutstandingToken.objects.get(jti=refresh["jti"])
        outstanding.token = str(refresh)
        outstanding.save(update_fields=["token"])

        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/password/change/", {
            "old_password": "Strong-Password-928!",
            "new_password": "New-Strong-Password-731!",
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        self.user.refresh_from_db()
        device.refresh_from_db()
        self.assertTrue(self.user.check_password("New-Strong-Password-731!"))
        self.assertEqual(self.user.auth_token_version, 2)
        self.assertFalse(device.is_active)
        self.assertTrue(BlacklistedToken.objects.filter(token=outstanding).exists())
        self.assertTrue(Notification.objects.filter(
            recipient=self.user, target_type="security_password"
        ).exists())
        self.assertTrue(SecurityAuditEvent.objects.filter(
            user=self.user, event_type=SecurityAuditEvent.EventType.PASSWORD_CHANGED
        ).exists())
        self.client.force_authenticate(user=None)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_str}")
        old_access_response = self.client.get("/api/v1/accounts/me/")
        self.assertEqual(old_access_response.status_code, 401)

    def test_password_change_rejects_incorrect_current_password(self):
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/v1/accounts/password/change/", {
            "old_password": "wrong-password",
            "new_password": "New-Strong-Password-731!",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Strong-Password-928!"))


@override_settings(
    SMS_BACKEND="kavenegar",
    KAVENEGAR_API_KEY="test-api-key",
    KAVENEGAR_SENDER="1000",
    DEBUG=False,
)
class KavenegarSMSGatewayTests(APITestCase):
    def test_gateway_receives_phone_and_message_without_logging_the_code(self):
        import json
        from unittest.mock import MagicMock
        from urllib.parse import parse_qs
        from apps.accounts.sms import send_verification_code

        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"return": {"status": 200}}
        ).encode("utf-8")
        with patch("apps.accounts.sms.urlopen", return_value=response) as mocked:
            send_verification_code("+989121234567", "123456")
        request = mocked.call_args.args[0]
        self.assertIn("/v1/test-api-key/sms/send.json", request.full_url)
        payload = parse_qs(request.data.decode("utf-8"))
        self.assertEqual(payload["receptor"], ["+989121234567"])
        self.assertIn("123456", payload["message"][0])
        self.assertEqual(payload["sender"], ["1000"])
        self.assertEqual(mocked.call_args.kwargs["timeout"], 10)

    def test_gateway_rejection_fails_closed(self):
        import json
        from unittest.mock import MagicMock
        from apps.accounts.sms import send_verification_code

        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"return": {"status": 401}}
        ).encode("utf-8")
        with patch("apps.accounts.sms.urlopen", return_value=response):
            with self.assertRaisesRegex(RuntimeError, "درگاه پیامک"):
                send_verification_code("+989121234567", "123456")


class PeerRatingTests(APITestCase):
    def test_bulk_rating_submission_is_rate_limited(self):
        cache.clear()
        author = User.objects.create_user(username="rating-throttle-author", password="Strong-Password-928!")
        self.client.force_authenticate(author)
        for index in range(11):
            subject = User.objects.create_user(
                username=f"rating-throttle-subject-{index}",
                password="Strong-Password-928!",
            )
            UserConnection.objects.create(
                requester=author, recipient=subject,
                status=UserConnection.Status.ACCEPTED,
            )
            response = self.client.post(
                f"/api/v1/accounts/profiles/{subject.public_id}/ratings/",
                {"score": 5, "reason": "همکاری خوب و مسئولیت‌پذیری در انجام تعهدات."},
                format="json",
            )
            self.assertEqual(response.status_code, 201 if index < 10 else 429, response.data)
        cache.clear()

    def setUp(self):
        self.author = User.objects.create_user(username="rating-author", password="Strong-Password-928!")
        self.subject = User.objects.create_user(username="rating-subject", password="Strong-Password-928!")
        self.other = User.objects.create_user(username="rating-other", password="Strong-Password-928!")
        self.connection = UserConnection.objects.create(
            requester=self.author, recipient=self.subject, status=UserConnection.Status.ACCEPTED
        )
        self.client.force_authenticate(self.author)

    def test_rating_requires_accepted_connection_and_reason(self):
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/accounts/profiles/{self.subject.public_id}/ratings/",
            {"score": 5, "reason": "تعامل بسیار خوبی داشت و مسئولیت‌پذیر بود."}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.client.force_authenticate(self.author)
        response = self.client.post(
            f"/api/v1/accounts/profiles/{self.subject.public_id}/ratings/",
            {"score": 5, "reason": "خوب"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_rating_is_created_once_and_public_only_after_three_reviews(self):
        endpoint = f"/api/v1/accounts/profiles/{self.subject.public_id}/ratings/"
        payload = {"score": 5, "reason": "تعامل بسیار خوبی داشت و مسئولیت‌پذیر بود."}
        first = self.client.post(endpoint, payload, format="json")
        self.assertEqual(first.status_code, 201, first.data)
        duplicate = self.client.post(endpoint, payload, format="json")
        self.assertEqual(duplicate.status_code, 400)
        hidden = self.client.get(endpoint)
        self.assertEqual(hidden.data["published"], False)
        for index in range(2):
            author = User.objects.create_user(username=f"rating-peer-{index}", password="Strong-Password-928!")
            UserConnection.objects.create(
                requester=author, recipient=self.subject, status=UserConnection.Status.ACCEPTED
            )
            UserRating.objects.create(
                connection=UserConnection.objects.get(requester=author, recipient=self.subject),
                author=author, subject=self.subject, score=4,
                reason="همکاری قابل قبول و ارتباط حرفه‌ای داشت."
            )
        published = self.client.get(endpoint)
        self.assertEqual(published.data["published"], True)
        self.assertEqual(published.data["count"], 3)
        self.assertEqual(len(published.data["reviews"]), 3)

    def test_subject_can_reply_once_to_rating(self):
        rating = UserRating.objects.create(
            connection=self.connection, author=self.author, subject=self.subject,
            score=4, reason="تعامل مناسب و پاسخ‌گویی به‌موقع داشت."
        )
        self.client.force_authenticate(self.subject)
        endpoint = f"/api/v1/accounts/ratings/{rating.public_id}/reply/"
        response = self.client.post(endpoint, {"response": "از بازخورد شما متشکرم."}, format="json")
        self.assertEqual(response.status_code, 200)
        duplicate = self.client.post(endpoint, {"response": "پاسخ دوم"}, format="json")
        self.assertEqual(duplicate.status_code, 400)



class UserRatingReportModerationTests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(username="rating-report-author", password="Strong-Password-928!")
        self.subject = User.objects.create_user(username="rating-report-subject", password="Strong-Password-928!")
        self.reporter = User.objects.create_user(username="rating-report-reporter", password="Strong-Password-928!")
        self.manager_user = User.objects.create_user(username="rating-report-manager", password="Strong-Password-928!")
        PlatformManagerAccount.objects.create(user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST)
        connection = UserConnection.objects.create(
            requester=self.author, recipient=self.subject, status=UserConnection.Status.ACCEPTED
        )
        self.rating = UserRating.objects.create(
            connection=connection, author=self.author, subject=self.subject,
            score=1, reason="رفتار نامناسب و عدم پایبندی به تعهدات کاری."
        )

    def test_rating_report_is_reviewed_and_hidden_with_audit(self):
        self.client.force_authenticate(self.reporter)
        endpoint = f"/api/v1/accounts/ratings/{self.rating.public_id}/reports/"
        created = self.client.post(endpoint, {
            "reason": "این نظر حاوی ادعای توهین‌آمیز و اطلاعات نادرست است."
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        duplicate = self.client.post(endpoint, {
            "reason": "این نظر حاوی ادعای توهین‌آمیز و اطلاعات نادرست است."
        }, format="json")
        self.assertEqual(duplicate.status_code, 400)
        report_id = created.data["public_id"]
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.manager_user, target_type="rating_report",
                target_id=report_id,
            ).count(),
            1,
        )

        self.client.force_authenticate(self.manager_user)
        queue = self.client.get("/api/v1/accounts/ratings/reports/")
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(len(queue.data["results"]), 1)
        reviewed = self.client.patch(
            f"/api/v1/accounts/ratings/reports/{report_id}/review/",
            {"outcome": "upheld", "review_note": "بررسی شواهد نشان داد نظر شامل محتوای ناقض قوانین است."},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)
        self.rating.refresh_from_db()
        self.assertTrue(self.rating.is_hidden)
        self.assertEqual(UserRatingModerationAudit.objects.filter(report__public_id=report_id).count(), 2)

    def test_rating_subject_can_appeal_and_successful_appeal_restores_rating(self):
        report = UserRatingReport.objects.create(
            rating=self.rating, reporter=self.reporter,
            reason="این نظر حاوی ادعای توهین‌آمیز و اطلاعات نادرست است.",
            status=UserRatingReport.Status.UPHELD,
            reviewer=self.manager_user, review_note="تصمیم اولیه", reviewed_at=timezone.now(),
        )
        self.rating.is_hidden = True
        self.rating.save(update_fields=["is_hidden"])
        self.client.force_authenticate(self.subject)
        appeal = self.client.post(
            f"/api/v1/accounts/ratings/reports/{report.public_id}/appeal/",
            {"body": "این نظر تجربه واقعی همکاری را بیان می‌کند و درخواست بازبینی دارم."},
            format="json",
        )
        self.assertEqual(appeal.status_code, 201, appeal.data)
        mine = self.client.get("/api/v1/accounts/ratings/reports/mine/")
        self.assertEqual(mine.status_code, 200, mine.data)
        self.assertEqual(mine.data["results"][0]["my_appeal"]["status"], "pending")
        self.client.force_authenticate(self.manager_user)
        reviewed = self.client.patch(
            f"/api/v1/accounts/ratings/report-appeals/{appeal.data['public_id']}/review/",
            {"outcome": "overturned", "review_note": "بررسی دوباره شواهد نشان داد مخفی‌سازی اشتباه بوده است."},
            format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)
        self.rating.refresh_from_db()
        report.refresh_from_db()
        self.assertFalse(self.rating.is_hidden)
        self.assertEqual(report.status, UserRatingReport.Status.DISMISSED)

    def test_non_manager_cannot_review_rating_report(self):
        report = UserRatingReport.objects.create(
            rating=self.rating, reporter=self.reporter,
            reason="این نظر حاوی ادعای توهین‌آمیز و اطلاعات نادرست است.",
        )
        self.client.force_authenticate(self.reporter)
        response = self.client.patch(
            f"/api/v1/accounts/ratings/reports/{report.public_id}/review/",
            {"outcome": "dismissed", "review_note": "بررسی انجام شد و تخلفی مشاهده نشد."},
            format="json",
        )
        self.assertEqual(response.status_code, 403)



    def test_rating_moderation_audit_is_append_only(self):
        report = UserRatingReport.objects.create(
            rating=self.rating, reporter=self.reporter,
            reason="این نظر حاوی ادعای توهین‌آمیز و اطلاعات نادرست است.",
        )
        event = UserRatingModerationAudit.objects.create(
            report=report, actor=self.reporter,
            action=UserRatingModerationAudit.Action.REPORTED,
        )
        with self.assertRaises(ValueError):
            UserRatingModerationAudit.objects.filter(pk=event.pk).update(metadata={"changed": True})
        with self.assertRaises(ValueError):
            UserRatingModerationAudit.objects.filter(pk=event.pk).delete()

@override_settings(REST_FRAMEWORK={"DEFAULT_THROTTLE_RATES": {"password_login": "20/minute"}})
class PasswordAccountLockoutTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.user = User.objects.create_user(
            username="credential-stuffing-target",
            password="Strong-Password-928!",
        )

    def test_five_wrong_passwords_trigger_account_cooldown(self):
        for _ in range(5):
            response = self.client.post("/api/v1/auth/token/", {
                "username": self.user.username,
                "password": "Definitely-Wrong-Password!",
            }, format="json")
            self.assertEqual(response.status_code, 401, response.data)

        digest = __import__("django.utils.crypto", fromlist=["salted_hmac"]).salted_hmac(
            "password-login-identifier", self.user.username.casefold()
        ).hexdigest()
        state = PasswordLoginAttemptState.objects.get(identifier_digest=digest)
        self.assertEqual(state.failed_attempts, 0)
        self.assertEqual(state.consecutive_lockouts, 1)
        self.assertGreater(state.locked_until, timezone.now())
        self.assertEqual(SecurityAuditEvent.objects.filter(
            user=self.user,
            event_type=SecurityAuditEvent.EventType.PASSWORD_LOGIN_FAILED,
            success=False,
        ).count(), 5)

    def test_correct_password_is_blocked_during_cooldown_and_works_after_expiry(self):
        for _ in range(5):
            self.client.post("/api/v1/auth/token/", {
                "username": self.user.username,
                "password": "Definitely-Wrong-Password!",
            }, format="json")

        blocked = self.client.post("/api/v1/auth/token/", {
            "username": self.user.username,
            "password": "Strong-Password-928!",
        }, format="json")
        self.assertEqual(blocked.status_code, 401)

        digest = __import__("django.utils.crypto", fromlist=["salted_hmac"]).salted_hmac(
            "password-login-identifier", self.user.username.casefold()
        ).hexdigest()
        state = PasswordLoginAttemptState.objects.get(identifier_digest=digest)
        state.locked_until = timezone.now() - timedelta(seconds=1)
        state.save(update_fields=["locked_until"])

        accepted = self.client.post("/api/v1/auth/token/", {
            "username": self.user.username,
            "password": "Strong-Password-928!",
        }, format="json")
        self.assertEqual(accepted.status_code, 200, accepted.data)
        state.refresh_from_db()
        self.assertEqual(state.failed_attempts, 0)
        self.assertEqual(state.consecutive_lockouts, 0)
        self.assertIsNone(state.locked_until)

