import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0008_google_identity"),
    ]

    operations = [
        migrations.AlterField(
            model_name="securityauditevent",
            name="event_type",
            field=models.CharField(
                choices=[
                    ("password_reset", "بازیابی رمز"),
                    ("phone_verified", "تأیید تلفن"),
                    ("otp_login", "ورود با کد یک‌بارمصرف"),
                    ("otp_login_failed", "تلاش ناموفق ورود با کد یک‌بارمصرف"),
                    ("google_login", "ورود با گوگل"),
                    ("google_linked", "اتصال حساب گوگل"),
                    ("logout", "خروج"),
                    ("logout_all", "خروج از همه نشست‌ها"),
                    ("session_revoked", "لغو نشست"),
                    ("new_device_login", "ورود از دستگاه جدید"),
                    ("device_revoked", "غیرفعال‌سازی دستگاه"),
                    ("password_changed", "تغییر رمز عبور"),
                ],
                max_length=32,
            ),
        ),
        migrations.CreateModel(
            name="UserDevice",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("public_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ("device_id", models.UUIDField()),
                ("device_name", models.CharField(blank=True, max_length=80)),
                ("user_agent", models.CharField(blank=True, max_length=500)),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                ("first_seen_at", models.DateTimeField(auto_now_add=True)),
                ("last_seen_at", models.DateTimeField(auto_now=True)),
                ("is_active", models.BooleanField(default=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="devices", to="accounts.user")),
            ],
            options={"ordering": ["-last_seen_at"]},
        ),
        migrations.AddConstraint(
            model_name="userdevice",
            constraint=models.UniqueConstraint(fields=("user", "device_id"), name="unique_account_device_id"),
        ),
        migrations.AddIndex(
            model_name="userdevice",
            index=models.Index(fields=["user", "is_active", "-last_seen_at"], name="acct_device_active_idx"),
        ),
    ]
