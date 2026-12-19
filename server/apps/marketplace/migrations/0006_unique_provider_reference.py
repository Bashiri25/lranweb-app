from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("marketplace", "0005_item_fulfillment")]
    operations = [
        migrations.AddConstraint(
            model_name="paymenttransaction",
            constraint=models.UniqueConstraint(
                condition=models.Q(("provider_reference", ""), _negated=True),
                fields=("provider", "provider_reference"),
                name="marketplace_provider_reference_uniq",
            ),
        ),
    ]
