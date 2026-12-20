from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0020_inventory_order_reservation_ledger"),
    ]

    operations = [
        migrations.AddField(
            model_name="orderitem",
            name="variant_title",
            field=models.CharField(blank=True, max_length=120),
        ),
    ]
