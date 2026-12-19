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
