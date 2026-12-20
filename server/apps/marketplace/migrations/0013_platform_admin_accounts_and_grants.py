from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0012_commission_snapshot_status"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformAdminAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("slot", models.CharField(choices=[("first", "مدیر اصلی اول"), ("second", "مدیر اصلی دوم")], max_length=8, unique=True)),
                ("display_name", models.CharField(blank=True, max_length=120)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="platform_admin_account", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="PlatformAdminGrant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("permission_code", models.CharField(choices=[
                    ("marketplace.submit_commission_change", "ثبت درخواست پورسانت"),
                    ("marketplace.approve_commission_change", "تأیید پورسانت"),
                    ("marketplace.submit_subscription_change", "ثبت درخواست اشتراک"),
                    ("marketplace.approve_subscription_change", "تأیید اشتراک"),
                    ("marketplace.submit_platform_discount_change", "ثبت درخواست تخفیف پلتفرم"),
                    ("marketplace.approve_platform_discount_change", "تأیید تخفیف پلتفرم"),
                ], max_length=64)),
                ("granted_at", models.DateTimeField(auto_now_add=True)),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("note", models.CharField(blank=True, max_length=500)),
                ("granted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="issued_platform_admin_grants", to=settings.AUTH_USER_MODEL)),
                ("revoked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="revoked_platform_admin_grants", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_admin_grants", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "indexes": [models.Index(fields=["user", "permission_code", "revoked_at"], name="marketplace_user_id_6af1bd_idx")],
                "constraints": [
                    models.UniqueConstraint(condition=models.Q(("revoked_at__isnull", True)), fields=("user", "permission_code"), name="uniq_active_platform_admin_grant"),
                    models.CheckConstraint(condition=(models.Q(("revoked_at__isnull", True), ("revoked_by__isnull", True)) | models.Q(("revoked_at__isnull", False), ("revoked_by__isnull", False))), name="platform_grant_revocation_actor_pair"),
                ],
            },
        ),
    ]
