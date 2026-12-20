from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0002_store_discount_codes"),
    ]

    operations = [
        migrations.AddField(
            model_name="storediscountredemption",
            name="is_released",
            field=models.BooleanField(default=False),
        ),
    ]
