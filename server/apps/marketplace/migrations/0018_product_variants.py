import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0017_inventory_movement_ledger"),
    ]

    operations = [
        migrations.CreateModel(
            name="ProductVariant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("title", models.CharField(max_length=120)),
                ("sku", models.CharField(blank=True, max_length=80)),
                ("attributes", models.JSONField(blank=True, default=dict)),
                ("price_amount", models.PositiveBigIntegerField(blank=True, null=True)),
                ("stock_quantity", models.PositiveIntegerField(default=0)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="variants", to="marketplace.product")),
            ],
            options={
                "ordering": ["id"],
                "constraints": [
                    models.UniqueConstraint(condition=~models.Q(("sku", "")), fields=("product", "sku"), name="uniq_product_variant_sku"),
                    models.CheckConstraint(condition=models.Q(("price_amount__isnull", True), ("price_amount__gt", 0), _connector="OR"), name="variant_price_positive"),
                ],
            },
        ),
        migrations.AddField(
            model_name="inventorymovement",
            name="variant",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inventory_movements", to="marketplace.productvariant"),
        ),
    ]
