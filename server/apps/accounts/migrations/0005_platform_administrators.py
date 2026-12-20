# Founder-only control panel accounts and direct messages.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0004_account_session"),
        ("accounts", "0004_user_allow_personalized_recommendations"),
    ]

    operations = [
        migrations.CreateModel(
            name="PlatformAdministrator",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("seat", models.CharField(
                    choices=[("founder_one", "مدیر کل اول"), ("founder_two", "مدیر کل دوم")],
                    max_length=20, unique=True,
                )),
                ("is_active", models.BooleanField(default=True)),
                ("profile_completed", models.BooleanField(default=False)),
                ("position", models.CharField(blank=True, default="", max_length=120)),
                ("bio", models.CharField(blank=True, default="", max_length=1000)),
                ("avatar_url", models.URLField(blank=True, default="", max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="platform_administrator",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={"ordering": ["seat"]},
        ),
        migrations.CreateModel(
            name="PlatformAdminMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("body", models.TextField(max_length=5000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("read_at", models.DateTimeField(blank=True, null=True)),
                ("recipient", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="platform_admin_messages_received",
                    to=settings.AUTH_USER_MODEL,
                )),
                ("sender", models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name="platform_admin_messages_sent",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                "ordering": ["created_at"],
                "indexes": [
                    models.Index(fields=["sender", "recipient", "created_at"], name="acc_padmin_msg_sender_idx"),
                    models.Index(fields=["recipient", "read_at"], name="acc_padmin_msg_recipient_idx"),
                ],
            },
        ),
    ]
