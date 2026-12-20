from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0019_order_item_variant"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="inventorymovement",
            name="order_item",
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="inventory_movements",
                to="marketplace.orderitem",
            ),
        ),
        migrations.AlterField(
            model_name="inventorymovement",
            name="reason",
            field=models.CharField(
                choices=[
                    ("initial", "ثبت اولیه"),
                    ("restock", "تأمین موجودی"),
                    ("correction", "اصلاح شمارش"),
                    ("damaged", "کالای آسیب‌دیده"),
                    ("returned", "مرجوعی قابل فروش"),
                    ("other", "سایر"),
                    ("order_reserved", "رزرو سفارش"),
                    ("order_released", "آزادسازی رزرو سفارش"),
                ],
                max_length=16,
            ),
        ),
    ]
