import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0003_order_commercial_snapshots"),
    ]

    operations = [
        migrations.CreateModel(
            name="SellerSettlement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("gross_amount", models.PositiveBigIntegerField()),
                ("discount_amount", models.PositiveBigIntegerField(default=0)),
                ("commission_amount", models.PositiveBigIntegerField(default=0)),
                ("net_amount", models.PositiveBigIntegerField()),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("status", models.CharField(choices=[("on_hold", "در انتظار تکمیل سفارش"), ("available", "آماده تسویه"), ("paid", "تسویه‌شده")], default="on_hold", max_length=12)),
                ("payout_reference", models.CharField(blank=True, max_length=160)),
                ("paid_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="seller_settlements", to="marketplace.order")),
                ("seller", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="settlements", to="marketplace.sellerprofile")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="sellersettlement",
            constraint=models.UniqueConstraint(fields=("order", "seller"), name="marketplace_order_seller_settlement_uniq"),
        ),
        migrations.AddConstraint(
            model_name="sellersettlement",
            constraint=models.CheckConstraint(condition=models.Q(("net_amount__lte", models.F("gross_amount"))), name="settlement_net_lte_gross"),
        ),
        migrations.AddIndex(
            model_name="sellersettlement",
            index=models.Index(fields=["seller", "status", "-created_at"], name="market_settle_seller_idx"),
        ),
        migrations.CreateModel(
            name="PlatformRevenueEntry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("commission_amount", models.PositiveBigIntegerField()),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("order", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="platform_revenue", to="marketplace.order")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="platformrevenueentry",
            index=models.Index(fields=["currency", "-created_at"], name="market_revenue_currency_idx"),
        ),
    ]
