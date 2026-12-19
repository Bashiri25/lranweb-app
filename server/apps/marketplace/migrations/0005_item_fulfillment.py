from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("marketplace", "0004_settlement_ledgers")]
    operations = [
        migrations.AddField(
            model_name="orderitem", name="fulfillment_status",
            field=models.CharField(choices=[("unfulfilled", "در انتظار آماده‌سازی"), ("processing", "در حال آماده‌سازی"), ("shipped", "ارسال‌شده"), ("delivered", "تحویل‌شده")], default="unfulfilled", max_length=12),
        ),
        migrations.AddField(
            model_name="orderitem", name="shipment_reference",
            field=models.CharField(blank=True, max_length=160),
        ),
    ]
