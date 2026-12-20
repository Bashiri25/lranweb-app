import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0013_manager_equity_opening_approval"),
    ]

    operations = [
        migrations.CreateModel(
            name="ManagerCommissionAllocation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("share_percent", models.DecimalField(decimal_places=2, max_digits=5)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("currency", models.CharField(max_length=3)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("commission_charge", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="manager_allocations", to="commercial.commissioncharge")),
                ("manager", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="commission_allocations", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="managercommissionallocation",
            constraint=models.UniqueConstraint(fields=("commission_charge", "manager"), name="mgr_commission_allocation_unique"),
        ),
        migrations.AddConstraint(
            model_name="managercommissionallocation",
            constraint=models.CheckConstraint(condition=models.Q(("share_percent__gte", 0), ("share_percent__lte", 100)), name="mgr_commission_share_range"),
        ),
        migrations.AddConstraint(
            model_name="managercommissionallocation",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gte", 0)), name="mgr_commission_amount_nonnegative"),
        ),
        migrations.CreateModel(
            name="ManagerCommissionPayoutRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=20)),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("beneficiary_name", models.CharField(max_length=180)),
                ("destination_iban", models.CharField(max_length=34)),
                ("status", models.CharField(choices=[("pending", "در صف پرداخت"), ("processing", "در حال واریز"), ("paid", "واریزشده"), ("failed", "ناموفق"), ("cancelled", "لغوشده")], default="pending", max_length=12)),
                ("provider_reference", models.CharField(blank=True, max_length=160)),
                ("failure_reason", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
                ("manager", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="commission_payout_requests", to="commercial.platformmanageraccount")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="managercommissionpayoutrequest",
            index=models.Index(fields=["manager", "status", "-created_at"], name="mgr_payout_status_idx"),
        ),
        migrations.AddConstraint(
            model_name="managercommissionpayoutrequest",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="mgr_payout_amount_positive"),
        ),
    ]
