from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("calendar", "0003_event_resources"),
    ]

    operations = [
        migrations.AlterField(
            model_name="resourcereservation",
            name="status",
            field=models.CharField(
                choices=[
                    ("reserved", "رزروشده"),
                    ("cancelled", "لغوشده"),
                    ("released", "آزادشده پس از پایان رویداد"),
                ],
                default="reserved",
                max_length=12,
            ),
        ),
    ]
