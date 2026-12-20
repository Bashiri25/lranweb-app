from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0007_participant_roles"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name="MessageReport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reason", models.CharField(choices=[("spam", "هرزنامه"), ("harassment", "آزار و تهدید"), ("scam", "کلاهبرداری"), ("inappropriate", "محتوای نامناسب"), ("other", "سایر")], max_length=20)),
                ("details", models.CharField(blank=True, default="", max_length=1000)),
                ("status", models.CharField(choices=[("pending", "در انتظار بررسی"), ("reviewed", "بررسی‌شده"), ("dismissed", "ردشده"), ("actioned", "اقدام انجام شد")], default="pending", max_length=12)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("message", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="reports", to="messaging.message")),
                ("reporter", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="message_reports", to=settings.AUTH_USER_MODEL)),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reviewed_message_reports", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(model_name="messagereport", constraint=models.UniqueConstraint(fields=("message", "reporter"), name="unique_message_reporter")),
    ]
