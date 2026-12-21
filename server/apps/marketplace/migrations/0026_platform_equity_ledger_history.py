import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("marketplace", "0025_platform_equity_governance"),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformEquityLedgerEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("entry_type", models.CharField(choices=[("initial_allocation", "تخصیص اولیه"), ("transfer_out", "انتقال خروجی"), ("transfer_in", "انتقال ورودی")], max_length=24)),
                ("shares_delta", models.BigIntegerField()),
                ("balance_before", models.PositiveBigIntegerField()),
                ("balance_after", models.PositiveBigIntegerField()),
                ("note", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="performed_platform_equity_ledger_entries", to=settings.AUTH_USER_MODEL)),
                ("holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="platform_equity_ledger_entries", to=settings.AUTH_USER_MODEL)),
                ("transfer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entries", to="marketplace.platformequitytransferrequest")),
            ],
            options={
                "ordering": ["created_at", "pk"],
                "indexes": [
                    models.Index(fields=["holder", "-created_at"], name="equity_ledger_holder_date_idx"),
                    models.Index(fields=["transfer"], name="equity_ledger_transfer_idx"),
                ],
            },
        ),
        migrations.AddConstraint(
            model_name="platformequityledgerentry",
            constraint=models.CheckConstraint(condition=models.Q(balance_after=models.F("balance_before") + models.F("shares_delta")), name="equity_ledger_balance_reconciles"),
        ),
        migrations.AddConstraint(
            model_name="platformequityledgerentry",
            constraint=models.CheckConstraint(condition=~models.Q(shares_delta=0), name="equity_ledger_nonzero_delta"),
        ),
    ]
