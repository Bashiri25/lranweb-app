from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("commercial", "0003_subscription_entitlements_voting")]
    operations = [
        migrations.CreateModel(
            name="CommissionCharge",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=__import__("uuid").uuid4, editable=False, unique=True)),
                ("scope", models.CharField(choices=[("marketplace", "بازارگاه"), ("services", "خدمات"), ("experts", "خدمات متخصصان"), ("investments", "سرمایه‌گذاری"), ("general", "عمومی")], max_length=20)),
                ("category", models.CharField(default="default", max_length=100)),
                ("target_type", models.CharField(max_length=40)),
                ("target_reference", models.CharField(max_length=100)),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("base_amount", models.PositiveBigIntegerField()),
                ("rate_percent", models.DecimalField(decimal_places=2, default=0, max_digits=5)),
                ("commission_amount", models.PositiveBigIntegerField(default=0)),
                ("assessed_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("rule", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="charges", to="commercial.commissionrule")),
            ],
            options={"ordering": ["-assessed_at", "-pk"]},
        ),
        migrations.AddConstraint(
            model_name="commissioncharge",
            constraint=models.UniqueConstraint(fields=("scope", "target_type", "target_reference"), name="commercial_commission_charge_target_uniq"),
        ),
        migrations.AddConstraint(
            model_name="commissioncharge",
            constraint=models.CheckConstraint(condition=models.Q(("rate_percent__gte", 0), ("rate_percent__lte", 100)), name="commercial_charge_rate_range"),
        ),
        migrations.AddIndex(
            model_name="commissioncharge",
            index=models.Index(fields=["scope", "category", "-assessed_at"], name="comm_charge_scope_idx"),
        ),
        migrations.AddIndex(
            model_name="commissioncharge",
            index=models.Index(fields=["target_type", "target_reference"], name="comm_charge_target_idx"),
        ),
    ]
