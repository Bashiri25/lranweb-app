from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0009_equity_register_ledger"),
    ]

    operations = [
        migrations.AlterField(
            model_name="managerequitytransferrequest",
            name="status",
            field=models.CharField(choices=[
                ("pending", "در انتظار تأیید مدیر دیگر"),
                ("approved", "انتقال ثبت‌شده در دفتر سهام"),
                ("rejected", "ردشده"),
                ("cancelled", "لغوشده"),
            ], default="pending", max_length=12),
        ),
    ]
