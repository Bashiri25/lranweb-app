from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("marketplace", "0026_platform_employee_requests"),
    ]

    operations = [
        migrations.AlterField(
            model_name="platformadmingrant",
            name="permission_code",
            field=models.CharField(
                choices=[
                    ("marketplace.submit_commission_change", "ثبت درخواست پورسانت"),
                    ("marketplace.approve_commission_change", "تأیید پورسانت"),
                    ("marketplace.submit_subscription_change", "ثبت درخواست اشتراک"),
                    ("marketplace.approve_subscription_change", "تأیید اشتراک"),
                    ("marketplace.submit_platform_discount_change", "ثبت درخواست تخفیف پلتفرم"),
                    ("marketplace.approve_platform_discount_change", "تأیید تخفیف پلتفرم"),
                    ("marketplace.submit_employee_request", "ارسال درخواست کارکنان"),
                ],
                max_length=64,
            ),
        ),
    ]
