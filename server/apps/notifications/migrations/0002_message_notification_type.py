from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="notification",
            name="notification_type",
            field=models.CharField(
                choices=[
                    ("system", "سیستمی"),
                    ("idea", "ایده"),
                    ("team", "تیم"),
                    ("service", "خدمات"),
                    ("order", "سفارش"),
                    ("message", "پیام"),
                ],
                default="system",
                max_length=12,
            ),
        ),
    ]
