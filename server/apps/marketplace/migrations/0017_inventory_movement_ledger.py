from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0016_merge_store_memberships"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="InventoryMovement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("quantity_delta", models.IntegerField()),
                ("quantity_before", models.PositiveIntegerField()),
                ("quantity_after", models.PositiveIntegerField()),
                ("reason", models.CharField(choices=[("initial", "ثبت اولیه"), ("restock", "تأمین موجودی"), ("correction", "اصلاح شمارش"), ("damaged", "کالای آسیب‌دیده"), ("returned", "مرجوعی قابل فروش"), ("other", "سایر")], max_length=16)),
                ("note", models.CharField(blank=True, max_length=500)),
                ("idempotency_key", models.CharField(max_length=100)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="inventory_movements", to=settings.AUTH_USER_MODEL)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="inventory_movements", to="marketplace.product")),
                ("seller", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="inventory_movements", to="marketplace.sellerprofile")),
            ],
            options={
                "ordering": ["-created_at", "-id"],
                "indexes": [
                    models.Index(fields=["seller", "-created_at"], name="inventory_store_created_idx"),
                    models.Index(fields=["product", "-created_at"], name="inventory_product_created_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(fields=("seller", "idempotency_key"), name="uniq_inventory_store_idempotency"),
                    models.CheckConstraint(condition=models.Q(("quantity_delta", 0), _negated=True), name="inventory_delta_nonzero"),
                    models.CheckConstraint(condition=models.Q(("quantity_after__gte", 0)), name="inventory_after_nonnegative"),
                ],
            },
        ),
    ]
