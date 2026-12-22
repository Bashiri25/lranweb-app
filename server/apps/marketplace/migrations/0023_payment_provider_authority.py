from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0002_paymenttransaction"),
        ("marketplace", "0022_persistent_shopping_cart"),
    ]

    operations = [
        migrations.AddField(
            model_name="paymenttransaction",
            name="provider_authority",
            field=models.CharField(blank=True, db_index=True, max_length=160),
        ),
        migrations.AddConstraint(
            model_name="paymenttransaction",
            constraint=models.UniqueConstraint(
                condition=~models.Q(provider_authority=""),
                fields=("provider", "provider_authority"),
                name="uniq_payment_provider_authority",
            ),
        ),
    ]
