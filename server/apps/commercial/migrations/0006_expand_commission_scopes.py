from django.db import migrations, models


COMMISSION_SCOPE_CHOICES = [
    ("marketplace", "بازارگاه"),
    ("services", "خدمات"),
    ("experts", "خدمات متخصصان"),
    ("investments", "سرمایه‌گذاری"),
    ("ideas", "ایده‌ها و فرصت‌ها"),
    ("communities", "انجمن‌ها و جوامع"),
    ("teams", "تیم‌ها و همکاری‌ها"),
    ("workspace", "فضای کاری و ابزارها"),
    ("digital_products", "محصولات دیجیتال"),
    ("advertising", "تبلیغات"),
    ("subscriptions", "اشتراک‌ها"),
    ("events", "رویدادها"),
    ("general", "عمومی"),
]


class Migration(migrations.Migration):
    dependencies = [("commercial", "0005_ideas_commission_scope")]

    operations = [
        migrations.AlterField(
            model_name="commissionrule",
            name="scope",
            field=models.CharField(choices=COMMISSION_SCOPE_CHOICES, max_length=20),
        ),
        migrations.AlterField(
            model_name="commissioncharge",
            name="scope",
            field=models.CharField(choices=COMMISSION_SCOPE_CHOICES, max_length=20),
        ),
    ]
