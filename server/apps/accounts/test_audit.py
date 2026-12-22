from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIRequestFactory

from .audit import get_client_ip, record_security_event
from .models import SecurityAuditEvent


class SecurityAuditTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.user = get_user_model().objects.create_user(
            username="audit-user",
            password="Strong-Password-928!",
        )

    def test_event_records_actor_and_never_requires_secret_payload(self):
        request = self.factory.post(
            "/api/v1/accounts/logout/",
            HTTP_USER_AGENT="test-agent",
        )
        request.user = self.user
        record_security_event(
            request,
            SecurityAuditEvent.EventType.LOGOUT,
            user=self.user,
        )

        event = SecurityAuditEvent.objects.get(user=self.user)
        self.assertEqual(event.event_type, "logout")
        self.assertEqual(event.user_agent, "test-agent")
        self.assertEqual(event.details, {})

    def test_untrusted_forwarded_header_is_ignored(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="203.0.113.10",
            HTTP_X_FORWARDED_FOR="198.51.100.77",
        )
        self.assertEqual(get_client_ip(request), "203.0.113.10")

    @override_settings(TRUSTED_PROXY_IPS=["10.0.0.2", "10.0.0.3"])
    def test_trusted_proxy_chain_resolves_first_untrusted_hop(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.3",
            HTTP_X_FORWARDED_FOR="198.51.100.77, 10.0.0.2",
        )
        self.assertEqual(get_client_ip(request), "198.51.100.77")

    @override_settings(TRUSTED_PROXY_IPS=["10.0.0.3"])
    def test_malformed_forwarded_header_falls_back_to_remote_address(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="10.0.0.3",
            HTTP_X_FORWARDED_FOR="not-an-ip, 10.0.0.2",
        )
        self.assertEqual(get_client_ip(request), "10.0.0.3")

    def test_sensitive_detail_keys_are_removed_recursively(self):
        request = self.factory.post("/", REMOTE_ADDR="192.0.2.10")
        request.user = self.user
        record_security_event(
            request,
            SecurityAuditEvent.EventType.LOGOUT,
            details={
                "session_jti": "safe-id",
                "refresh_token": "must-not-be-saved",
                "nested": {"password": "must-not-be-saved", "reason": "user-request"},
            },
        )

        event = SecurityAuditEvent.objects.get(user=self.user)
        self.assertEqual(event.details, {
            "session_jti": "safe-id",
            "nested": {"reason": "user-request"},
        })
