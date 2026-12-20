from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0008_discount_funding_and_reusable_codes"),
    ]

    operations = [
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="platform_discount_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="seller_payable_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
    ]
