from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.marketplace.models import PlatformAdminAccount


class Command(BaseCommand):
    help = "Bind two existing password-protected accounts to the two primary platform administrator slots."

    def add_arguments(self, parser):
        parser.add_argument("--first", required=True, help="Username for primary administrator one")
        parser.add_argument("--second", required=True, help="Username for primary administrator two")

    @transaction.atomic
    def handle(self, *args, **options):
        first_name = options["first"].strip()
        second_name = options["second"].strip()
        if not first_name or not second_name or first_name == second_name:
            raise CommandError("Two different non-empty usernames are required.")

        User = get_user_model()
        try:
            first = User.objects.select_for_update().get(username=first_name, is_active=True)
            second = User.objects.select_for_update().get(username=second_name, is_active=True)
        except User.DoesNotExist as exc:
            raise CommandError("Both accounts must already exist and be active.") from exc

        if not first.has_usable_password() or not second.has_usable_password():
            raise CommandError("Set a strong, unique password for both accounts before assigning administrator access.")
        if not all(user.phone_verified and user.phone_number for user in (first, second)):
            raise CommandError("Verify a unique phone number for both administrators before enabling two-factor login.")
        if any(user.is_staff or user.is_superuser for user in (first, second)):
            raise CommandError("Platform administrators must use separate non-staff, non-superuser accounts.")

        assignments = (
            (first, PlatformAdminAccount.Slot.FIRST, "مدیر اصلی اول"),
            (second, PlatformAdminAccount.Slot.SECOND, "مدیر اصلی دوم"),
        )
        for user, slot, display_name in assignments:
            existing_slot = PlatformAdminAccount.objects.filter(slot=slot).first()
            existing_user = PlatformAdminAccount.objects.filter(user=user).first()
            if existing_slot and existing_slot.user_id != user.pk:
                raise CommandError(f"The {slot} slot is already assigned. Reassignment requires a separate audited procedure.")
            if existing_slot and not existing_slot.is_active:
                raise CommandError(f"The {slot} slot is inactive; reactivation requires a separate reviewed procedure.")
            if existing_user and existing_user.slot != slot:
                raise CommandError(f"User {user.username} is already assigned to the other primary administrator slot.")
            PlatformAdminAccount.objects.get_or_create(
                slot=slot,
                defaults={"user": user, "display_name": display_name, "is_active": True},
            )

        if PlatformAdminAccount.objects.filter(is_active=True).count() != 2:
            raise CommandError("Exactly two active primary administrator accounts must be configured.")
        self.stdout.write(self.style.SUCCESS("Both primary platform administrator accounts are configured."))
