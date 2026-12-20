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
                    ("phone_verified", "تأیید تلفن"),
                    ("otp_login", "ورود با کد یک‌بارمصرف"),
                    ("admin_pw_challenge", "درخواست ورود مدیر پلتفرم"),
                    ("admin_login_success", "ورود موفق مدیر پلتفرم"),
                    ("admin_login_failed", "ورود ناموفق مدیر پلتفرم"),
                    ("logout", "خروج"),
                    ("logout_all", "خروج از همه نشست‌ها"),
                    ("session_revoked", "لغو نشست"),
                    ("equity_initialized", "مقداردهی اولیه سهام پلتفرم"),
                    ("equity_transfer_created", "ثبت درخواست انتقال سهام"),
                    ("equity_transfer_decided", "تعیین تکلیف انتقال سهام"),
                    ("employee_request_submitted", "ثبت درخواست کارکنان"),
                    ("employee_request_decided", "تعیین تکلیف درخواست کارکنان"),
                ],
            ),
        ),
    ]
