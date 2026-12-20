from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("commercial", "0019_encrypt_existing_payout_ibans"),
    ]

    operations = [
        migrations.AddField(
            model_name="commissioncharge",
            name="allocation_status",
            field=models.CharField(
                choices=[
                    ("pending", "در انتظار تخصیص"),
                    ("allocated", "تخصیص‌شده"),
                    ("blocked", "متوقف‌شده برای بررسی"),
                ],
                default="pending",
                max_length=12,
            ),
        ),
        migrations.AddField(
            model_name="commissioncharge",
            name="allocation_error",
            field=models.CharField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name="commissioncharge",
            name="allocation_attempted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
