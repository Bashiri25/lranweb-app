# Generated for store-owned discount codes.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="StoreDiscountCode",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=40)),
                ("discount_type", models.CharField(choices=[("percent", "درصدی"), ("fixed", "مبلغ ثابت")], max_length=10)),
                ("value", models.PositiveBigIntegerField()),
                ("max_discount_amount", models.PositiveBigIntegerField(blank=True, null=True)),
                ("minimum_order_amount", models.PositiveBigIntegerField(default=0)),
                ("starts_at", models.DateTimeField()),
                ("ends_at", models.DateTimeField()),
                ("usage_limit", models.PositiveIntegerField(blank=True, null=True)),
                ("per_user_limit", models.PositiveIntegerField(default=1)),
                ("usage_count", models.PositiveIntegerField(default=0)),
                ("applies_to_all_products", models.BooleanField(default=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("products", models.ManyToManyField(blank=True, related_name="store_discount_codes", to="marketplace.product")),
                ("seller", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="discount_codes", to="marketplace.sellerprofile")),
            ],
        ),
        migrations.AddField(
            model_name="order",
            name="subtotal_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="order",
            name="discount_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="order",
            name="discount_code",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="orders", to="marketplace.storediscountcode"),
        ),
        migrations.CreateModel(
            name="StoreDiscountRedemption",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("discount_amount", models.PositiveBigIntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("discount_code", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="redemptions", to="marketplace.storediscountcode")),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="discount_redemptions", to="marketplace.order")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="store_discount_redemptions", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(
            model_name="storediscountcode",
            constraint=models.UniqueConstraint(fields=("code",), name="uniq_store_discount_code"),
        ),
        migrations.AddConstraint(
            model_name="storediscountcode",
            constraint=models.CheckConstraint(condition=models.Q(("value__gt", 0)), name="store_discount_value_positive"),
        ),
        migrations.AddConstraint(
            model_name="storediscountcode",
            constraint=models.CheckConstraint(condition=models.Q(("per_user_limit__gt", 0)), name="store_discount_per_user_positive"),
        ),
        migrations.AddIndex(
            model_name="storediscountcode",
            index=models.Index(fields=["seller", "is_active", "starts_at", "ends_at"], name="marketplace_seller_56d3a2_idx"),
        ),
        migrations.AddConstraint(
            model_name="storediscountredemption",
            constraint=models.UniqueConstraint(fields=("discount_code", "order"), name="uniq_discount_order_redemption"),
        ),
        migrations.AddIndex(
            model_name="storediscountredemption",
            index=models.Index(fields=["discount_code", "user"], name="marketplace_discount_8a3c7b_idx"),
        ),
    ]
