from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0010_commission_snapshots_and_allocation_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="commission_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="seller_receivable_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="commission_status",
            field=models.CharField(choices=[("pending", "در انتظار محاسبه"), ("calculated", "محاسبه‌شده")], default="pending", max_length=16),
        ),
    ]
