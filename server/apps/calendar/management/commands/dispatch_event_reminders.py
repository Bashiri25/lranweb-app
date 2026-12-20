from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.calendar.models import (
    CalendarEvent, EventParticipant, EventReminderDelivery,
)


class Command(BaseCommand):
    help = "Create idempotent in-app reminders for upcoming accepted calendar events."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run one scan and exit.")
        parser.add_argument("--sleep", type=float, default=60.0, help="Seconds between scans.")

    def handle(self, *args, **options):
        sleep_seconds = options["sleep"]
        if not 5 <= sleep_seconds <= 3600:
            from django.core.management.base import CommandError
            raise CommandError("--sleep must be between 5 and 3600 seconds")

        while True:
            self.dispatch_due_reminders()
            if options["once"]:
                return
            import time
            time.sleep(sleep_seconds)

    def dispatch_due_reminders(self):
        now = timezone.now()
        offsets = (1440, 60, 15)
        events = CalendarEvent.objects.filter(
            status=CalendarEvent.Status.SCHEDULED,
            starts_at__gt=now,
        ).prefetch_related("participants__user").order_by("starts_at")

        created_count = 0
        for event in events.iterator(chunk_size=200):
            for offset in offsets:
                scheduled_for = event.starts_at - timedelta(minutes=offset)
                # A short grace window avoids sending stale 60-minute reminders
                # when the scheduler was offline and the event is already near.
                if scheduled_for > now or scheduled_for < now - timedelta(minutes=5):
                    continue
                attendees = event.participants.filter(
                    response=EventParticipant.Response.ACCEPTED
                ).select_related("user")
                for attendee in attendees:
                    try:
                        with transaction.atomic():
                            EventReminderDelivery.objects.create(
                                event=event,
                                participant=attendee,
                                offset_minutes=offset,
                                scheduled_for=scheduled_for,
                            )
                            Notification.objects.create(
                                recipient=attendee.user,
                                actor=event.organizer,
                                notification_type=Notification.Type.SYSTEM,
                                title="یادآوری رویداد",
                                body=f"رویداد «{event.title}» تا {offset} دقیقه دیگر آغاز می‌شود.",
                                target_type="calendar_event",
                                target_id=str(event.public_id),
                            )
                        created_count += 1
                    except IntegrityError:
                        # The unique delivery key makes repeated scans safe.
                        continue
        self.stdout.write(self.style.SUCCESS(
            f"Created {created_count} reminder notification(s)."
        ))
