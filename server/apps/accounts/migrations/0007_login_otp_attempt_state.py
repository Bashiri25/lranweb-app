# Generated manually for the persistent login OTP cooldown state.
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0006_user_connection"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="LoginOTPAttemptState",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("failed_attempts", models.PositiveSmallIntegerField(default=0)),
                ("consecutive_lockouts", models.PositiveSmallIntegerField(default=0)),
                ("locked_until", models.DateTimeField(blank=True, null=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="login_otp_attempt_state", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "وضعیت محدودیت کد ورود یک‌بارمصرف",
                "verbose_name_plural": "وضعیت محدودیت کد ورود یک‌بارمصرف",
            },
        ),
    ]
