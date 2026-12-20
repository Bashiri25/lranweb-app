import time

from django.core.management.base import BaseCommand, CommandError

from apps.marketplace.services import expire_overdue_orders


class Command(BaseCommand):
    help = "Release stock and discount reservations for expired unpaid orders."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=100)
        parser.add_argument("--loop", action="store_true")
        parser.add_argument("--interval", type=int, default=60)

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        interval = options["interval"]
        if batch_size < 1 or batch_size > 1000:
            raise CommandError("--batch-size must be between 1 and 1000")
        if interval < 5:
            raise CommandError("--interval must be at least 5 seconds")

        while True:
            count = expire_overdue_orders(batch_size=batch_size)
            self.stdout.write(self.style.SUCCESS(
                f"Expired {count} overdue unpaid order(s)."
            ))
            if not options["loop"]:
                break
            time.sleep(interval)
