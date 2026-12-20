from django.db import migrations, models


def backfill_seller_payable(apps, schema_editor):
    Allocation = apps.get_model("marketplace", "SellerPaymentAllocation")
    for row in Allocation.objects.only("pk", "net_paid_amount", "discount_amount").iterator():
        row.seller_payable_amount = row.net_paid_amount + row.discount_amount
        row.save(update_fields=["seller_payable_amount"])


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0008_discount_funding_and_reusable_codes"),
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
            field=models.PositiveBigIntegerField(blank=True, null=True),
        ),
        migrations.RunPython(backfill_seller_payable, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="sellerpaymentallocation",
            name="seller_payable_amount",
            field=models.PositiveBigIntegerField(),
        ),
    ]
