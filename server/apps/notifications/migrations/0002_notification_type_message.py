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
                    ("message", "پیام"),
                    ("service", "خدمات"),
                    ("order", "سفارش"),
                ],
                default="system",
                max_length=12,
            ),
        ),
    ]
