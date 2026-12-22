from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0002_paymenttransaction"),
        ("marketplace", "0006_order_payment_deadline"),
    ]

    operations = [
        migrations.CreateModel(
            name="PaymentCapture",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("provider", models.CharField(max_length=40)),
                ("provider_reference", models.CharField(max_length=160)),
                ("amount", models.PositiveBigIntegerField()),
                ("currency", models.CharField(default="IRR", max_length=3)),
                ("verified_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payment_captures", to="marketplace.order")),
                ("transaction", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="capture", to="marketplace.paymenttransaction")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("provider", "provider_reference"), name="uniq_provider_capture_reference"),
                    models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="payment_capture_amount_positive"),
                ],
            },
        ),
        migrations.CreateModel(
            name="SellerPaymentAllocation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("subtotal_amount", models.PositiveBigIntegerField()),
                ("discount_amount", models.PositiveBigIntegerField(default=0)),
                ("net_paid_amount", models.PositiveBigIntegerField()),
                ("capture", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="seller_allocations", to="marketplace.paymentcapture")),
                ("seller", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payment_allocations", to="marketplace.sellerprofile")),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(fields=("capture", "seller"), name="uniq_capture_seller_allocation"),
                    models.CheckConstraint(condition=models.Q(("net_paid_amount__gte", 0)), name="seller_allocation_net_nonnegative"),
                ],
            },
        ),
    ]
