from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0004_user_allow_personalized_recommendations"),
    ]

    operations = [
        migrations.AlterField(
            model_name="securityauditevent",
            name="event_type",
            field=models.CharField(
                max_length=32,
                choices=[
                    ("password_reset", "بازیابی رمز"),
                    ("password_changed", "تغییر رمز عبور"),
                    ("phone_verified", "تأیید تلفن"),
                    ("otp_login", "ورود با کد یک‌بارمصرف"),
                    ("logout", "خروج"),
                    ("logout_all", "خروج از همه نشست‌ها"),
                    ("session_revoked", "لغو نشست"),
                ],
            ),
        ),
    ]
