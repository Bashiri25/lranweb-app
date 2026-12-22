from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.marketplace.models import PlatformAdminAccount
from apps.organization.models import Organization, OrganizationMember


class Command(BaseCommand):
    help = "Create the platform organization and bind the two active platform-admin slots as its directors."

    @transaction.atomic
    def handle(self, *args, **options):
        admins = list(
            PlatformAdminAccount.objects.filter(is_active=True)
            .select_related("user")
            .order_by("slot")
        )
        if len(admins) != 2 or len({item.user_id for item in admins}) != 2:
            raise CommandError(
                "Exactly two distinct active PlatformAdminAccount slots are required."
            )

        slug = "ideafarin"
        organization, created = Organization.objects.get_or_create(
            slug=slug,
            defaults={
                "name": "ایده‌آفرین",
                "currency": "IRR",
                "is_active": True,
            },
        )
        if not organization.is_active:
            raise CommandError("The platform organization exists but is inactive.")

        admin_ids = {item.user_id for item in admins}
        other_directors = OrganizationMember.objects.filter(
            organization=organization,
            is_director=True,
            status=OrganizationMember.Status.ACTIVE,
        ).exclude(user_id__in=admin_ids)
        if other_directors.exists():
            raise CommandError(
                "An active director is not one of the two platform-admin accounts; review memberships manually."
            )

        for index, account in enumerate(admins, start=1):
            membership, created_membership = OrganizationMember.objects.get_or_create(
                organization=organization,
                user=account.user,
                defaults={
                    "member_type": OrganizationMember.MemberType.FOUNDER,
                    "position": f"مدیر اصلی {index}",
                    "department": "مدیریت",
                    "is_director": True,
                    "status": OrganizationMember.Status.ACTIVE,
                    "joined_on": timezone.localdate(),
                },
            )
            if not created_membership:
                membership.member_type = OrganizationMember.MemberType.FOUNDER
                membership.position = f"مدیر اصلی {index}"
                membership.department = "مدیریت"
                membership.is_director = True
                membership.status = OrganizationMember.Status.ACTIVE
                membership.ended_on = None
                membership.save(update_fields=[
                    "member_type", "position", "department", "is_director",
                    "status", "ended_on", "updated_at",
                ])

        active_directors = OrganizationMember.objects.filter(
            organization=organization,
            is_director=True,
            status=OrganizationMember.Status.ACTIVE,
        ).count()
        if active_directors != 2:
            raise CommandError("Organization bootstrap did not produce exactly two active directors.")

        self.stdout.write(self.style.SUCCESS(
            f"Organization '{organization.slug}' is ready with two active platform directors."
        ))
