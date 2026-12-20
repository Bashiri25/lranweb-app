from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0023_payment_provider_authority"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="paymenttransaction",
            constraint=models.UniqueConstraint(
                condition=models.Q(status="pending"),
                fields=("order",),
                name="uniq_pending_payment_per_order",
            ),
        ),
    ]
