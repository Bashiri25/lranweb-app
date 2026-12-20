from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0011_commission_settlement_fields"),
    ]

    operations = [
        migrations.AlterField(
            model_name="orderitem",
            name="commission_status",
            field=models.CharField(
                choices=[
                    ("awaiting_rule", "در انتظار نرخ"),
                    ("awaiting_basis", "در انتظار تعیین مبنای پورسانت"),
                    ("awaiting_capture", "در انتظار تأیید پرداخت"),
                    ("calculated", "محاسبه‌شده"),
                ],
                default="awaiting_basis",
                max_length=20,
            ),
        ),
    ]
