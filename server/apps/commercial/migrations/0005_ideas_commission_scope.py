from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("commercial", "0004_immutable_commission_charges")]
    operations = [
        migrations.AlterField(
            model_name="commissionrule",
            name="scope",
            field=models.CharField(
                choices=[
                    ("marketplace", "بازارگاه"),
                    ("services", "خدمات"),
                    ("experts", "خدمات متخصصان"),
                    ("investments", "سرمایه‌گذاری"),
                    ("ideas", "ایده‌ها و فرصت‌ها"),
                    ("general", "عمومی"),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name="commissioncharge",
            name="scope",
            field=models.CharField(
                choices=[
                    ("marketplace", "بازارگاه"),
                    ("services", "خدمات"),
                    ("experts", "خدمات متخصصان"),
                    ("investments", "سرمایه‌گذاری"),
                    ("ideas", "ایده‌ها و فرصت‌ها"),
                    ("general", "عمومی"),
                ],
                max_length=20,
            ),
        ),
    ]
