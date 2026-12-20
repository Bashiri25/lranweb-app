from datetime import timedelta
import uuid

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import OutboxEvent


def _get_or_validate_idempotent_event(*, idempotency_key, event_type, payload,
                                      aggregate_type, aggregate_id, using):
    existing = OutboxEvent.objects.using(using).filter(
        idempotency_key=idempotency_key
    ).first()
    if existing is None:
        return None
    if (
        existing.event_type != event_type
        or existing.payload != payload
        or existing.aggregate_type != aggregate_type
        or existing.aggregate_id != aggregate_id
    ):
        raise ValueError(
            "idempotency_key is already assigned to a different event payload or aggregate"
        )
    return existing


def record_event(*, event_type, payload=None, aggregate_type="", aggregate_id="",
                 idempotency_key=None, max_attempts=8, using="default"):
    """Persist an event. Call inside the same atomic block as the domain write."""
    if not isinstance(event_type, str) or not event_type.strip() or len(event_type.strip()) > 120:
        raise ValueError("event_type must be a non-empty string of at most 120 characters")
    event_type = event_type.strip()
    if payload is not None and not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    payload = payload or {}
    if not isinstance(aggregate_type, str):
        raise ValueError("aggregate_type must be a string")
    aggregate_type = aggregate_type.strip()
    aggregate_id = str(aggregate_id)
    if len(aggregate_type) > 80 or len(aggregate_id) > 80:
        raise ValueError("aggregate identifiers must be at most 80 characters")
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not 1 <= max_attempts <= 100:
        raise ValueError("max_attempts must be an integer between 1 and 100")
    if idempotency_key is not None:
        if not isinstance(idempotency_key, str) or not idempotency_key.strip() or len(idempotency_key.strip()) > 160:
            raise ValueError("idempotency_key must be a non-empty string of at most 160 characters")
        idempotency_key = idempotency_key.strip()
        existing = _get_or_validate_idempotent_event(
            idempotency_key=idempotency_key, event_type=event_type,
            payload=payload, aggregate_type=aggregate_type,
            aggregate_id=aggregate_id, using=using,
        )
        if existing:
            return existing, False
    try:
        with transaction.atomic(using=using):
            event = OutboxEvent.objects.using(using).create(
                event_type=event_type,
                payload=payload,
                aggregate_type=aggregate_type,
                aggregate_id=aggregate_id,
                idempotency_key=idempotency_key,
                max_attempts=max_attempts,
            )
        return event, True
    except IntegrityError:
        if idempotency_key is None:
            raise
        existing = _get_or_validate_idempotent_event(
            idempotency_key=idempotency_key, event_type=event_type,
            payload=payload, aggregate_type=aggregate_type,
            aggregate_id=aggregate_id, using=using,
        )
        if existing:
            return existing, False
        raise


def claim_events(*, limit=50, lease_seconds=60, using="default"):
    """Claim due events with a lease; handlers must remain idempotent."""
    if not 1 <= limit <= 500:
        raise ValueError("limit must be between 1 and 500")
    if not 10 <= lease_seconds <= 3600:
        raise ValueError("lease_seconds must be between 10 and 3600")
    now = timezone.now()
    claimed = []
    with transaction.atomic(using=using):
        queryset = (OutboxEvent.objects.using(using)
            .select_for_update(skip_locked=True)
            .filter(processed_at__isnull=True, failed_at__isnull=True,
                    available_at__lte=now)
            .filter(models_q_lock_expired(now))
            .order_by("available_at", "created_at")[:limit])
        for event in queryset:
            event.locked_until = now + timedelta(seconds=lease_seconds)
            event.lease_token = uuid.uuid4()
            event.attempts += 1
            event.save(using=using, update_fields=["locked_until", "lease_token", "attempts"])
            claimed.append(event)
    return claimed


def models_q_lock_expired(now):
    from django.db.models import Q
    return Q(locked_until__isnull=True) | Q(locked_until__lte=now)


def acknowledge_event(event_id, *, lease_token, using="default"):
    """Acknowledge only while the caller still owns the active lease."""
    if lease_token is None:
        return False
    updated = OutboxEvent.objects.using(using).filter(
        public_id=event_id, lease_token=lease_token, locked_until__gt=timezone.now(),
        processed_at__isnull=True, failed_at__isnull=True,
    ).update(processed_at=timezone.now(), locked_until=None, lease_token=None, last_error="")
    return updated == 1


def retry_event(event_id, *, lease_token, error, using="default"):
    """Reschedule only when the caller presents the current, unexpired lease token."""
    if lease_token is None:
        return False
    now = timezone.now()
    with transaction.atomic(using=using):
        event = OutboxEvent.objects.using(using).select_for_update().filter(
            public_id=event_id, lease_token=lease_token, locked_until__gt=now,
            processed_at__isnull=True, failed_at__isnull=True,
        ).first()
        if event is None:
            return False
        event.last_error = str(error)[:1000]
        event.locked_until = None
        event.lease_token = None
        if event.attempts >= event.max_attempts:
            event.failed_at = now
        else:
            delay = min(3600, 2 ** min(event.attempts, 10))
            event.available_at = now + timedelta(seconds=delay)
        event.save(using=using, update_fields=["last_error", "locked_until", "lease_token", "failed_at", "available_at"])
        return True
