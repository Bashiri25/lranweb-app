from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import OutboxEvent
from .services import acknowledge_event, claim_events, record_event, retry_event


class OutboxEventTests(TestCase):
    def test_record_event_is_idempotent(self):
        first, created_first = record_event(
            event_type="idea.created", payload={"idea_id": "abc"}, idempotency_key="idea:abc:created"
        )
        second, created_second = record_event(
            event_type="idea.created", payload={"idea_id": "abc"}, idempotency_key="idea:abc:created"
        )
        self.assertTrue(created_first)
        self.assertFalse(created_second)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(OutboxEvent.objects.count(), 1)

    def test_reusing_idempotency_key_with_different_payload_is_rejected(self):
        record_event(
            event_type="idea.created",
            payload={"idea_id": "first"},
            aggregate_type="idea",
            aggregate_id="first",
            idempotency_key="idea:event:1",
        )
        with self.assertRaises(ValueError):
            record_event(
                event_type="idea.created",
                payload={"idea_id": "different"},
                aggregate_type="idea",
                aggregate_id="first",
                idempotency_key="idea:event:1",
            )
        self.assertEqual(OutboxEvent.objects.count(), 1)

    def test_reusing_idempotency_key_with_different_event_type_is_rejected(self):
        record_event(
            event_type="idea.created",
            payload={"idea_id": "first"},
            idempotency_key="idea:event:2",
        )
        with self.assertRaises(ValueError):
            record_event(
                event_type="idea.deleted",
                payload={"idea_id": "first"},
                idempotency_key="idea:event:2",
            )

    def test_event_rejects_unsafe_retry_limits_and_overlong_aggregate_ids(self):
        with self.assertRaises(ValueError):
            record_event(event_type="idea.created", max_attempts=0)
        with self.assertRaises(ValueError):
            record_event(event_type="idea.created", aggregate_id="x" * 81)
        self.assertEqual(OutboxEvent.objects.count(), 0)

    def test_invalid_payload_is_rejected(self):
        with self.assertRaises(ValueError):
            record_event(event_type="idea.created", payload=["not", "an", "object"])

    def test_claim_and_acknowledge(self):
        event, _ = record_event(event_type="team.task.created")
        claimed = claim_events(limit=10)
        self.assertEqual([item.pk for item in claimed], [event.pk])
        event.refresh_from_db()
        self.assertEqual(event.attempts, 1)
        self.assertIsNotNone(event.locked_until)
        self.assertIsNotNone(event.lease_token)
        lease_token = claimed[0].lease_token
        self.assertTrue(acknowledge_event(event.public_id, lease_token=lease_token))
        event.refresh_from_db()
        self.assertIsNotNone(event.processed_at)
        self.assertIsNone(event.locked_until)

    def test_claim_does_not_return_live_lease(self):
        event, _ = record_event(event_type="message.created")
        OutboxEvent.objects.filter(pk=event.pk).update(locked_until=timezone.now() + timedelta(minutes=5))
        self.assertEqual(claim_events(), [])

    def test_stale_lease_token_cannot_acknowledge_or_retry(self):
        event, _ = record_event(event_type="security.login.failed")
        claimed = claim_events()[0]
        stale_token = claimed.lease_token
        OutboxEvent.objects.filter(pk=event.pk).update(lease_token=__import__("uuid").uuid4())
        self.assertFalse(acknowledge_event(event.public_id, lease_token=stale_token))
        self.assertFalse(retry_event(event.public_id, lease_token=stale_token, error="stale"))
        event.refresh_from_db()
        self.assertIsNone(event.processed_at)
        self.assertIsNone(event.failed_at)

    def test_retry_uses_backoff_and_eventually_fails(self):
        event, _ = record_event(event_type="payment.settled")
        OutboxEvent.objects.filter(pk=event.pk).update(max_attempts=2)
        first_claim = claim_events()[0]
        self.assertTrue(retry_event(event.public_id, lease_token=first_claim.lease_token, error="temporary failure"))
        event.refresh_from_db()
        self.assertIsNone(event.failed_at)
        self.assertGreater(event.available_at, timezone.now())
        OutboxEvent.objects.filter(pk=event.pk).update(available_at=timezone.now())
        second_claim = claim_events()[0]
        self.assertTrue(retry_event(event.public_id, lease_token=second_claim.lease_token, error="still failing"))
        event.refresh_from_db()
        self.assertIsNotNone(event.failed_at)
        self.assertEqual(event.last_error, "still failing")


from io import StringIO
from unittest.mock import patch

from django.core.management import call_command

from . import registry


class OutboxWorkerCommandTests(TestCase):
    def setUp(self):
        self.original_handlers = registry._HANDLERS.copy()
        registry._HANDLERS.clear()

    def tearDown(self):
        registry._HANDLERS.clear()
        registry._HANDLERS.update(self.original_handlers)

    def test_registered_handler_is_called_and_event_acknowledged(self):
        seen = []

        @registry.register("test.worker.success")
        def handle(event):
            seen.append(event.public_id)

        event, _ = record_event(event_type="test.worker.success")
        call_command("process_outbox", once=True, stdout=StringIO())
        event.refresh_from_db()
        self.assertEqual(seen, [event.public_id])
        self.assertIsNotNone(event.processed_at)
        self.assertIsNone(event.lease_token)

    def test_missing_handler_is_retried_without_being_executed(self):
        event, _ = record_event(event_type="test.worker.unregistered")
        call_command("process_outbox", once=True, stdout=StringIO())
        event.refresh_from_db()
        self.assertIsNone(event.processed_at)
        self.assertIsNone(event.failed_at)
        self.assertIsNone(event.lease_token)
        self.assertIn("No handler registered", event.last_error)

    def test_handler_failure_is_retried_and_exception_text_is_not_persisted(self):
        @registry.register("test.worker.failure")
        def fail(_event):
            raise RuntimeError("secret-token-must-not-be-stored")

        event, _ = record_event(event_type="test.worker.failure")
        call_command("process_outbox", once=True, stdout=StringIO())
        event.refresh_from_db()
        self.assertIsNone(event.processed_at)
        self.assertIn("handler execution failed", event.last_error)
        self.assertNotIn("secret-token", event.last_error)

    def test_failed_event_requeue_requires_confirmation_and_resets_attempts(self):
        from django.core.management.base import CommandError
        from django.core.management import call_command

        event, _ = record_event(event_type="test.worker.dead_letter", max_attempts=1)
        claimed = claim_events()[0]
        self.assertTrue(retry_event(
            event.public_id, lease_token=claimed.lease_token, error="permanent failure"
        ))
        event.refresh_from_db()
        self.assertIsNotNone(event.failed_at)

        with self.assertRaises(CommandError):
            call_command("requeue_outbox_event", str(event.public_id))

        call_command("requeue_outbox_event", str(event.public_id), confirm=True)
        event.refresh_from_db()
        self.assertIsNone(event.failed_at)
        self.assertEqual(event.attempts, 0)
        self.assertIsNone(event.locked_until)
        self.assertIsNone(event.lease_token)
        self.assertLessEqual(event.available_at, timezone.now())

    def test_duplicate_handler_registration_is_rejected(self):
        @registry.register("test.worker.duplicate")
        def first(_event):
            return None

        with self.assertRaises(ValueError):
            registry.register("test.worker.duplicate")(lambda _event: None)
