from datetime import timedelta

from django.db import migrations, models
import django.utils.timezone
import apps.marketplace.models


def backfill_payment_deadlines(apps, schema_editor):
    Order = apps.get_model("marketplace", "Order")
    for order in Order.objects.only("pk", "created_at").iterator():
        order.payment_expires_at = order.created_at + timedelta(minutes=15)
        order.save(update_fields=["payment_expires_at"])


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0005_multistore_ownership_and_public_slug"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="payment_expires_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
        migrations.RunPython(backfill_payment_deadlines, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="order",
            name="payment_expires_at",
            field=models.DateTimeField(
                db_index=True,
                default=apps.marketplace.models.default_order_payment_expiry,
            ),
        ),
    ]
