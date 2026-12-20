from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0016_manager_equity_recipient_and_terms"),
    ]

    operations = [
        migrations.CreateModel(
            name="EquityHolderCommissionAllocation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("share_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("currency", models.CharField(max_length=3)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("commission_charge", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="holder_allocations", to="commercial.commissioncharge")),
                ("holder", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="commission_allocations", to="commercial.equityholder")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="equityholdercommissionallocation",
            constraint=models.UniqueConstraint(fields=("commission_charge", "holder"), name="holder_commission_allocation_unique"),
        ),
        migrations.AddConstraint(
            model_name="equityholdercommissionallocation",
            constraint=models.CheckConstraint(condition=models.Q(("share_percent__gte", 0), ("share_percent__lte", 100)), name="holder_commission_share_range"),
        ),
        migrations.AddConstraint(
            model_name="equityholdercommissionallocation",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gte", 0)), name="holder_commission_amount_nonnegative"),
        ),
    ]
