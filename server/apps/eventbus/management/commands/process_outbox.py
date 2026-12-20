import logging
import time

from django.core.management.base import BaseCommand, CommandError

from apps.eventbus.registry import get_handler
from apps.eventbus.services import acknowledge_event, claim_events, retry_event

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Process durable internal outbox events using explicitly registered handlers."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Process one batch and exit.")
        parser.add_argument("--limit", type=int, default=25, help="Maximum events per batch (1-500).")
        parser.add_argument("--lease-seconds", type=int, default=60, help="Lease duration (10-3600).")
        parser.add_argument("--sleep", type=float, default=2.0, help="Seconds between empty batches.")
        parser.add_argument("--database", default="default", help="Django database alias.")

    def handle(self, *args, **options):
        limit = options["limit"]
        lease_seconds = options["lease_seconds"]
        sleep_seconds = options["sleep"]
        if not 1 <= limit <= 500:
            raise CommandError("--limit must be between 1 and 500")
        if not 10 <= lease_seconds <= 3600:
            raise CommandError("--lease-seconds must be between 10 and 3600")
        if not 0.1 <= sleep_seconds <= 60:
            raise CommandError("--sleep must be between 0.1 and 60 seconds")

        database = options["database"]
        while True:
            events = claim_events(limit=limit, lease_seconds=lease_seconds, using=database)
            if not events:
                if options["once"]:
                    return
                time.sleep(sleep_seconds)
                continue

            for event in events:
                handler = get_handler(event.event_type)
                if handler is None:
                    error = f"No handler registered for event type: {event.event_type}"
                    retry_event(event.public_id, lease_token=event.lease_token,
                                error=error, using=database)
                    logger.warning("Outbox event %s deferred: no handler registered", event.public_id)
                    continue

                try:
                    handler(event)
                except Exception as exc:  # handler failures must not stop the worker loop
                    # Do not persist or log exception messages: they may contain secrets.
                    retry_event(event.public_id, lease_token=event.lease_token,
                                error=f"{type(exc).__name__}: handler execution failed",
                                using=database)
                    logger.error("Outbox handler failed for event %s (%s)",
                                 event.public_id, type(exc).__name__)
                    continue

                acknowledged = acknowledge_event(
                    event.public_id, lease_token=event.lease_token, using=database
                )
                if not acknowledged:
                    # The lease expired or was reclaimed. The handler must be idempotent.
                    logger.error("Outbox event %s completed but lease acknowledgement was rejected",
                                 event.public_id)

            if options["once"]:
                return
