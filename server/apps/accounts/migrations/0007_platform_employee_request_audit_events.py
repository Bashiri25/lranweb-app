from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0006_usersession"),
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
                    ("password_login", "ورود با رمز عبور"),
                    ("admin_pw_challenge", "درخواست ورود مدیر پلتفرم"),
                    ("admin_login_success", "ورود موفق مدیر پلتفرم"),
                    ("admin_login_failed", "ورود ناموفق مدیر پلتفرم"),
                    ("admin_profile_updated", "به‌روزرسانی پروفایل مدیر پلتفرم"),
                    ("logout", "خروج"),
                    ("logout_all", "خروج از همه نشست‌ها"),
                    ("session_revoked", "لغو نشست"),
                    ("equity_initialization_proposed", "پیشنهاد مقداردهی اولیه سهام"),
                    ("equity_initialization_decided", "تصمیم درباره مقداردهی اولیه سهام"),
                    ("equity_initialized", "مقداردهی اولیه دفتر سهام"),
                    ("equity_transfer_created", "ثبت درخواست انتقال سهام"),
                    ("equity_transfer_decided", "تصمیم درباره انتقال سهام"),
                    ("employee_request_submitted", "ثبت درخواست کارمند"),
                    ("employee_request_decided", "تصمیم درباره درخواست کارمند"),
                ],
            ),
        ),
    ]
