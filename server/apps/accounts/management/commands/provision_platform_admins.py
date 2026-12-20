from decouple import config

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import PlatformAdministrator


class Command(BaseCommand):
    help = "Provision the two founder-only platform administrator accounts from environment variables."

    def handle(self, *args, **options):
        User = get_user_model()
        seats = [
            ("founder_one", "PLATFORM_ADMIN_1_USERNAME", "PLATFORM_ADMIN_1_PASSWORD"),
            ("founder_two", "PLATFORM_ADMIN_2_USERNAME", "PLATFORM_ADMIN_2_PASSWORD"),
        ]
        for seat, username_key, password_key in seats:
            username = config(username_key, default="").strip()
            password = config(password_key, default="")
            if not username or not password:
                raise CommandError(
                    f"Set {username_key} and {password_key} in the server environment. "
                    "Credentials are never generated or stored in source code."
                )
            existing_seat = PlatformAdministrator.objects.filter(seat=seat).select_related("user").first()
            if existing_seat and existing_seat.user.username != username:
                raise CommandError(
                    f"{seat} is already assigned. Use the existing account; this command will not replace it."
                )
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User(username=username, is_active=True, is_staff=False, is_superuser=False)
                user.set_password(password)
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Created account for {seat}."))
            else:
                if user.is_staff or user.is_superuser:
                    raise CommandError(
                        f"{username} has Django staff/superuser privileges. Use a dedicated non-staff account."
                    )
                self.stdout.write(f"Using existing account {username}; its password was not changed.")
            assigned_elsewhere = PlatformAdministrator.objects.filter(user=user).exclude(seat=seat).exists()
            if assigned_elsewhere:
                raise CommandError(f"{username} is already assigned to another founder seat.")
            profile, created = PlatformAdministrator.objects.get_or_create(
                seat=seat, defaults={"user": user}
            )
            if profile.user_id != user.id:
                raise CommandError(f"{seat} is assigned to a different account.")
            if created:
                self.stdout.write(self.style.SUCCESS(f"Assigned {seat} to {username}."))
            else:
                self.stdout.write(f"{seat} is already provisioned.")
        self.stdout.write(self.style.SUCCESS(
            "Both founder seats are provisioned. No shareholding or equity data was collected."
        ))
