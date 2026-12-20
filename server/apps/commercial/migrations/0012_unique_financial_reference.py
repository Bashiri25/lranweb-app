from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0011_financial_ledger"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="financialtransaction",
            constraint=models.UniqueConstraint(
                condition=~models.Q(("external_reference", "")),
                fields=("account", "external_reference"),
                name="commercial_fin_tx_external_ref_uniq",
            ),
        ),
    ]
