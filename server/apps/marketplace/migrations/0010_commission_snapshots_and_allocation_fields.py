from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0009_platform_change_approval_audit"),
    ]

    operations = [
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="platform_discount_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="sellerpaymentallocation",
            name="seller_payable_amount",
            field=models.PositiveBigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="commission_rate_bps",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="commission_rule_version",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="commission_basis",
            field=models.CharField(blank=True, choices=[("seller_gross", "مبلغ اصلی فروشنده"), ("customer_paid", "مبلغ پرداختی مشتری")], max_length=20, null=True),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="commission_amount",
            field=models.PositiveBigIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="commission_status",
            field=models.CharField(choices=[("awaiting_rule", "در انتظار نرخ"), ("awaiting_basis", "در انتظار تعیین مبنای پورسانت"), ("calculated", "محاسبه‌شده")], default="awaiting_basis", max_length=20),
        ),
        migrations.AddField(
            model_name="platformcommissionrule",
            name="commission_basis",
            field=models.CharField(blank=True, choices=[("seller_gross", "مبلغ اصلی فروشنده"), ("customer_paid", "مبلغ پرداختی مشتری")], max_length=20, null=True),
        ),
    ]
