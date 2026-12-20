from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0007_verified_payment_capture_allocations"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformCommissionRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("scope", models.CharField(choices=[("global", "کل پلتفرم"), ("category", "دسته‌بندی"), ("seller", "فروشگاه")], max_length=12)),
                ("category_key", models.CharField(blank=True, max_length=120)),
                ("rate_bps", models.PositiveIntegerField()),
                ("effective_from", models.DateTimeField(db_index=True)),
                ("effective_until", models.DateTimeField(blank=True, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("version", models.PositiveIntegerField(default=1)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("seller", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="commission_rules", to="marketplace.sellerprofile")),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(condition=models.Q(("rate_bps__lte", 10000)), name="commission_rate_at_most_100pct"),
                    models.CheckConstraint(condition=models.Q(("effective_until__isnull", True), ("effective_until__gt", models.F("effective_from")), _connector="OR"), name="commission_rule_valid_period"),
                    models.UniqueConstraint(fields=("scope", "category_key", "seller", "version"), name="uniq_commission_rule_version"),
                ],
            },
        ),
        migrations.CreateModel(
            name="PlatformSubscriptionPlan",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.SlugField(max_length=60)),
                ("title", models.CharField(max_length=120)),
                ("description", models.TextField(blank=True)),
                ("price_amount", models.PositiveBigIntegerField()),
                ("duration_days", models.PositiveIntegerField()),
                ("features", models.JSONField(blank=True, default=dict)),
                ("limits", models.JSONField(blank=True, default=dict)),
                ("is_active", models.BooleanField(default=False)),
                ("version", models.PositiveIntegerField(default=1)),
                ("effective_from", models.DateTimeField()),
                ("effective_until", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("code", "version"), name="uniq_subscription_plan_version"),
                    models.CheckConstraint(condition=models.Q(("duration_days__gt", 0)), name="subscription_duration_positive"),
                    models.CheckConstraint(condition=models.Q(("effective_until__isnull", True), ("effective_until__gt", models.F("effective_from")), _connector="OR"), name="subscription_plan_valid_period"),
                ],
            },
        ),
        migrations.CreateModel(
            name="PlatformChangeRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("category", models.CharField(choices=[("commission", "پورسانت"), ("subscription", "اشتراک"), ("platform_discount", "تخفیف پلتفرم")], db_index=True, max_length=24)),
                ("action", models.CharField(max_length=24)),
                ("payload", models.JSONField()),
                ("status", models.CharField(choices=[("pending", "در انتظار تأیید"), ("approved", "تأییدشده"), ("rejected", "ردشده"), ("cancelled", "لغوشده"), ("applied", "اجراشده")], db_index=True, default="pending", max_length=12)),
                ("rejection_reason", models.TextField(blank=True)),
                ("requested_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("applied_at", models.DateTimeField(blank=True, null=True)),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="approved_platform_change_requests", to=settings.AUTH_USER_MODEL)),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_change_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-requested_at"],
                "constraints": [
                    models.CheckConstraint(condition=models.Q(("approved_by__isnull", True), models.Q(("approved_by", models.F("requested_by"))).__invert__(), _connector="OR"), name="platform_change_two_distinct_admins"),
                ],
                "indexes": [models.Index(fields=["category", "status", "requested_at"], name="marketplace_catega_6c1a8b_idx")],
            },
        ),
    ]
