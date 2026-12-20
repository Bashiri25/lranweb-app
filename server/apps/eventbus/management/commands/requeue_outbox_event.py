import uuid

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.eventbus.models import OutboxEvent


class Command(BaseCommand):
    help = "Requeue one failed outbox event after an operator-reviewed incident."

    def add_arguments(self, parser):
        parser.add_argument("public_id", help="Public UUID of the failed event.")
        parser.add_argument("--confirm", action="store_true", help="Confirm that replay was reviewed.")
        parser.add_argument("--database", default="default", help="Django database alias.")

    def handle(self, *args, **options):
        if not options["confirm"]:
            raise CommandError("Requeue requires --confirm after reviewing the failed event.")
        try:
            public_id = uuid.UUID(options["public_id"])
        except (ValueError, TypeError, AttributeError):
            raise CommandError("public_id must be a valid UUID.")

        database = options["database"]
        with transaction.atomic(using=database):
            event = (OutboxEvent.objects.using(database)
                     .select_for_update()
                     .filter(public_id=public_id).first())
            if event is None:
                raise CommandError("Outbox event was not found.")
            if event.processed_at is not None:
                raise CommandError("Processed events cannot be requeued.")
            if event.failed_at is None:
                raise CommandError("Only failed events can be requeued.")
            event.failed_at = None
            event.attempts = 0
            event.available_at = timezone.now()
            event.locked_until = None
            event.lease_token = None
            event.last_error = ""
            event.save(using=database, update_fields=[
                "failed_at", "attempts", "available_at", "locked_until",
                "lease_token", "last_error",
            ])
        self.stdout.write(self.style.SUCCESS(f"Requeued outbox event {public_id}"))
