from django.db.models import Q

from .models import CalendarEvent, EventParticipant


def find_schedule_conflict(*, user, starts_at, ends_at, exclude_event_id=None):
    """Return one overlapping accepted/hosted event, without exposing it to callers."""
    events = CalendarEvent.objects.filter(
        status=CalendarEvent.Status.SCHEDULED,
        starts_at__lt=ends_at,
        ends_at__gt=starts_at,
    ).filter(
        Q(organizer=user)
        | Q(participants__user=user, participants__response=EventParticipant.Response.ACCEPTED)
    ).distinct()
    if exclude_event_id is not None:
        events = events.exclude(pk=exclude_event_id)
    return events.order_by("starts_at").first()
