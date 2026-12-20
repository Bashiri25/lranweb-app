from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0008_manager_equity_transfer"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="platformmanageraccount",
            name="equity_percent",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=5),
        ),
        migrations.AddConstraint(
            model_name="platformmanageraccount",
            constraint=models.CheckConstraint(condition=models.Q(("equity_percent__gte", 0), ("equity_percent__lte", 100), _connector="AND"), name="platform_manager_equity_range"),
        ),
        migrations.CreateModel(
            name="EquityHolder",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("name", models.CharField(max_length=180)),
                ("identifier", models.CharField(max_length=180, unique=True)),
                ("equity_percent", models.DecimalField(decimal_places=2, default=0, max_digits=5)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.AddConstraint(
            model_name="equityholder",
            constraint=models.CheckConstraint(condition=models.Q(("equity_percent__gte", 0), ("equity_percent__lte", 100), _connector="AND"), name="equity_holder_percent_range"),
        ),
        migrations.AddField(
            model_name="managerequitytransferrequest",
            name="recipient_holder",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="incoming_transfer_requests", to="commercial.equityholder"),
        ),
        migrations.CreateModel(
            name="EquityLedgerEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("entry_type", models.CharField(choices=[("transfer_in", "دریافت سهام"), ("opening_balance", "ثبت اولیه سهام")], max_length=20)),
                ("amount_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("balance_before", models.DecimalField(decimal_places=2, max_digits=5)),
                ("balance_after", models.DecimalField(decimal_places=2, max_digits=5)),
                ("source_balance_before", models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ("source_balance_after", models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="equity_ledger_entries", to=settings.AUTH_USER_MODEL)),
                ("holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entries", to="commercial.equityholder")),
                ("source_manager", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="equity_ledger_entries", to="commercial.platformmanageraccount")),
                ("transfer_request", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="ledger_entry", to="commercial.managerequitytransferrequest")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="equityledgerentry",
            constraint=models.CheckConstraint(condition=models.Q(("amount_percent__gt", 0), ("amount_percent__lte", 100), _connector="AND"), name="equity_ledger_amount_range"),
        ),
    ]
