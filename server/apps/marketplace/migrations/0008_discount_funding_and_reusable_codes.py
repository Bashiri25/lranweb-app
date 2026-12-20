from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0007_verified_payment_capture_allocations"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="storediscountcode",
            name="uniq_store_discount_code",
        ),
        migrations.AlterField(
            model_name="storediscountcode",
            name="seller",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="discount_codes",
                to="marketplace.sellerprofile",
            ),
        ),
        migrations.AddField(
            model_name="storediscountcode",
            name="issuer",
            field=models.CharField(
                choices=[("seller", "فروشنده"), ("platform", "پلتفرم")],
                db_index=True,
                default="seller",
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="storediscountcode",
            name="is_exhausted",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="storediscountcode",
            name="deleted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="storediscountredemption",
            name="seller_allocations",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddConstraint(
            model_name="storediscountcode",
            constraint=models.UniqueConstraint(
                condition=models.Q(("deleted_at__isnull", True), ("is_active", True)),
                fields=("code",),
                name="uniq_active_discount_code",
            ),
        ),
    ]
