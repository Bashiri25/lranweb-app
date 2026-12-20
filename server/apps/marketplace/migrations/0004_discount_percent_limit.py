from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0003_release_cancelled_discounts"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="storediscountcode",
            constraint=models.CheckConstraint(
                condition=~models.Q(("discount_type", "percent")) | models.Q(("value__lte", 100)),
                name="discount_percent_max_100",
            ),
        ),
    ]
