from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIRequestFactory
from .audit import record_security_event
from .models import SecurityAuditEvent

class SecurityAuditTests(TestCase):
    def test_event_records_actor_and_never_requires_secret_payload(self):
        user = get_user_model().objects.create_user(username="audit-user", password="Strong-Password-928!")
        request = APIRequestFactory().post("/api/v1/accounts/logout/", HTTP_USER_AGENT="test-agent")
        request.user = user
        record_security_event(request, SecurityAuditEvent.EventType.LOGOUT, user=user)
        event = SecurityAuditEvent.objects.get(user=user)
        self.assertEqual(event.event_type, "logout")
        self.assertEqual(event.user_agent, "test-agent")
        self.assertEqual(event.details, {})

    @patch("apps.accounts.audit.SecurityAuditEvent.objects.create", side_effect=RuntimeError("database unavailable"))
    def test_best_effort_mode_does_not_raise(self, create_event):
        request = APIRequestFactory().post("/sensitive/")
        request.user = get_user_model()()
        record_security_event(
            request, SecurityAuditEvent.EventType.LOGOUT, raise_on_error=False
        )
        create_event.assert_called_once()

    @patch("apps.accounts.audit.SecurityAuditEvent.objects.create", side_effect=RuntimeError("database unavailable"))
    def test_critical_mode_raises_to_abort_outer_transaction(self, create_event):
        request = APIRequestFactory().post("/sensitive/")
        request.user = get_user_model()()
        with self.assertRaisesRegex(RuntimeError, "database unavailable"):
            record_security_event(
                request, SecurityAuditEvent.EventType.EQUITY_INITIALIZED,
                raise_on_error=True,
            )
        create_event.assert_called_once()

    def test_security_audit_events_are_append_only(self):
        user = get_user_model().objects.create_user(
            username="immutable-audit-user", password="Strong-Password-928!"
        )
        request = APIRequestFactory().post("/api/v1/accounts/logout/")
        request.user = user
        record_security_event(
            request, SecurityAuditEvent.EventType.LOGOUT, user=user
        )
        event = SecurityAuditEvent.objects.get(user=user)
        event.success = False
        with self.assertRaisesRegex(RuntimeError, "append-only"):
            event.save()
        with self.assertRaisesRegex(RuntimeError, "cannot be deleted"):
            event.delete()
