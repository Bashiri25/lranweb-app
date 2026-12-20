from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("commercial", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="discountredemption", name="status",
            field=models.CharField(choices=[("reserved", "رزروشده برای سفارش"), ("consumed", "مصرف‌شده"), ("released", "آزادشده")], default="reserved", max_length=10),
        ),
    ]
