from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0006_unique_provider_reference"),
        ("commercial", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="commission_pricing_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="commission_rule",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="marketplace_order_items",
                to="commercial.commissionrule",
            ),
        ),
    ]
