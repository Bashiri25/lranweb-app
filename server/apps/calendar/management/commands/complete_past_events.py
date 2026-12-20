from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.calendar.models import CalendarEvent, ResourceReservation


class Command(BaseCommand):
    help = "Mark ended scheduled events as completed and release their reserved resources."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run one pass and exit.")
        parser.add_argument("--batch-size", type=int, default=200)

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        if not 1 <= batch_size <= 2000:
            raise CommandError("--batch-size must be between 1 and 2000")

        now = timezone.now()
        completed_total = 0

        while True:
            with transaction.atomic():
                events = list(
                    CalendarEvent.objects.select_for_update()
                    .filter(
                        status=CalendarEvent.Status.SCHEDULED,
                        ends_at__lte=now,
                    )
                    .order_by("ends_at", "id")[:batch_size]
                )
                if not events:
                    break

                event_ids = [event.pk for event in events]
                ResourceReservation.objects.filter(
                    event_id__in=event_ids,
                    status=ResourceReservation.Status.RESERVED,
                ).update(
                    status=ResourceReservation.Status.RELEASED,
                    cancelled_at=None,
                )
                CalendarEvent.objects.filter(
                    pk__in=event_ids,
                    status=CalendarEvent.Status.SCHEDULED,
                ).update(
                    status=CalendarEvent.Status.COMPLETED,
                    updated_at=now,
                )
                completed_total += len(event_ids)

            if len(events) < batch_size:
                break

        self.stdout.write(self.style.SUCCESS(
            f"Marked {completed_total} past event(s) as completed."
        ))
