from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0008_platform_commercial_controls"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="platformchangerequest",
            options={
                "ordering": ["-requested_at"],
                "permissions": [
                    ("submit_commission_change", "ثبت درخواست تغییر پورسانت"),
                    ("approve_commission_change", "تأیید تغییر پورسانت"),
                    ("submit_subscription_change", "ثبت درخواست تغییر اشتراک"),
                    ("approve_subscription_change", "تأیید تغییر اشتراک"),
                    ("submit_platform_discount_change", "ثبت درخواست تخفیف پلتفرم"),
                    ("approve_platform_discount_change", "تأیید تغییر تخفیف پلتفرم"),
                ],
            },
        ),
        migrations.CreateModel(
            name="PlatformChangeDecision",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("decision", models.CharField(choices=[("approved", "تأیید"), ("rejected", "رد"), ("cancelled", "لغو")], max_length=12)),
                ("note", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_change_decisions", to=settings.AUTH_USER_MODEL)),
                ("request", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="decisions", to="marketplace.platformchangerequest")),
            ],
        ),
    ]
