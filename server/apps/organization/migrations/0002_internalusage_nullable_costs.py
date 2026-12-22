from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("organization", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="internalserviceusage",
            name="retail_value",
            field=models.PositiveBigIntegerField(blank=True, default=None, null=True, verbose_name="ارزش عادی خدمت"),
        ),
        migrations.AlterField(
            model_name="internalserviceusage",
            name="internal_cost",
            field=models.PositiveBigIntegerField(blank=True, default=None, null=True, verbose_name="هزینه تمام‌شده داخلی"),
        ),
    ]
